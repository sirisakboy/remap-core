using System.Diagnostics;
using System.Security.Cryptography;

namespace EcuArchId;

/// <summary>
/// Scores every architecture in the signature database against a file:
/// instruction patterns (vs. what random/foreign bytes would produce), call-target reuse,
/// and layout rules (vector tables, boot headers). Plain counting and Poisson statistics; no training.
/// </summary>
public sealed class Analyzer(SignatureDb? db = null)
{
    public const double PatternCap = 30;
    public const double CallCap = 30;
    public const double CallWeight = 0.8;
    public const double ContainerPoints = 60;
    public const double UnknownThreshold = 6;

    public SignatureDb Db { get; } = db ?? SignatureDb.LoadDefault();

    public AnalysisResult AnalyzeFile(string path) => Analyze(File.ReadAllBytes(path), Path.GetFileName(path));

    public AnalysisResult Analyze(byte[] raw, string name)
    {
        var sw = Stopwatch.StartNew();
        var image = FirmwareImage.FromBytes(raw);
        var data = image.Data;
        var stats = new ByteStats(data);
        var result = new AnalysisResult
        {
            FileName = name,
            FileSize = raw.LongLength,
            Sha256 = Convert.ToHexString(SHA256.HashData(raw)),
            Image = image,
            Stats = stats,
            Candidates = [],
            Strings = VendorStrings.Find(raw),
        };

        if (image.FormatDetail != null) result.Notes.Add(image.FormatDetail);
        if (!image.IsFirmwareLike)
        {
            result.Elapsed = sw.Elapsed;
            return result;
        }
        if (stats.ActiveBytes < 512)
        {
            result.Notes.Add("ไฟล์เกือบทั้งหมดเป็นพื้นที่ว่าง (0xFF/0x00) ไม่มีโค้ดให้ตรวจ");
            result.Elapsed = sw.Elapsed;
            return result;
        }

        var structures = StructureChecks.All.ToDictionary(kv => kv.Key, kv => kv.Value(data, stats));
        var control = new ControlSampler(data, stats);
        // Architectures are scored independently, so use every core.
        var scored = new Candidate[Db.Architectures.Count];
        Parallel.For(0, scored.Length, i => scored[i] = Score(Db.Architectures[i], data, stats, structures, image, control));
        result.Candidates.AddRange(scored);
        SuppressEndianTwins(result.Candidates);

        AssignConfidence(result.Candidates);
        foreach (var c in result.Candidates.Where(c => c.Confidence > 0)) ApplyVariant(c, image);

        if (stats.ErasedFraction > 0.85) result.Notes.Add($"ไฟล์ว่าง (0xFF/0x00) {stats.ErasedFraction:P0} มีส่วนที่เป็นข้อมูลจริงน้อย ผลอาจคลาดเคลื่อน");
        if (stats.RandomFraction > 0.5) result.Notes.Add($"ข้อมูล {stats.RandomFraction:P0} สุ่มมากผิดปกติ อาจถูกเข้ารหัสหรือบีบอัด");
        if (stats.ActiveBytes < 8 * 1024) result.Notes.Add($"มีข้อมูลจริงเพียง {stats.ActiveBytes / 1024.0:0.#} KB ผลอาจคลาดเคลื่อน");
        if (result.Best == null) result.Notes.Add("ไม่พบรูปแบบคำสั่งที่ชัดเจน อาจเป็นไฟล์ข้อมูล/calibration อย่างเดียว ไฟล์เข้ารหัส หรือ CPU ที่ยังไม่มีในฐานข้อมูล");

        result.Elapsed = sw.Elapsed;
        return result;
    }

    private static Candidate Score(ArchDef arch, byte[] data, ByteStats stats, Dictionary<string, StructureHit?> structures, FirmwareImage image, ControlSampler controlPositions)
    {
        var c = new Candidate { Arch = arch, GhidraLanguage = arch.Ghidra };
        var align = arch.Align;
        var freq = stats.ByteFrequency;

        // 1) Instruction patterns: count hits per alignment phase.
        // Instructions sit on one alignment phase (normally 0, but a dump may start mid-word). The phase
        // with the most weighted hits is used; the other phases become the baseline.
        var counts = arch.Patterns.Select(p => CountByPhase(p.Pattern, data, stats, align)).ToList();
        var phase = 0;
        if (align > 1)
        {
            var best = arch.Patterns.Select((p, i) => p.Weight * counts[i][0]).Sum();
            for (var ph = 1; ph < align; ph++)
            {
                var sum = arch.Patterns.Select((p, i) => p.Weight * counts[i][ph]).Sum();
                if (sum > best * 1.2) { best = sum; phase = ph; }
            }
        }
        c.Phase = phase;

        // Compilers differ (GCC, GHS, Tasking, Renesas CC), so an architecture is not punished for idioms
        // its compiler never emits: only the three strongest independent patterns count.
        var scored = new List<double>();
        var positions = Math.Max(1, stats.ActiveBytes / align);
        var returnSeen = false;
        var hasStrongReturn = false;
        for (var i = 0; i < arch.Patterns.Count; i++)
        {
            var p = arch.Patterns[i];
            var k = counts[i][phase];
            var lambda = Baseline(p.Pattern, counts[i], phase, positions, freq, p.ForeignRate * stats.ActiveBytes / 1024.0);
            var surprise = Stat.PoissonSurprise(k, lambda);
            // A single fixed byte with no alignment to exploit carries no information against the file's own byte mix.
            var informative = p.Pattern.FixedBits > 8 || align > 1;
            var points = informative ? Math.Min(1.0, p.Weight / 1.5) * Math.Min(surprise, PatternCap) : 0;
            scored.Add(points);
            if (p.Role == "return" && p.Pattern.FixedBits >= 16)
            {
                hasStrongReturn = true;
                if (surprise >= 3) returnSeen = true;
            }
            c.Items.Add(new EvidenceItem(EvidenceKind.Pattern, p.Name, p.Pattern.Describe(), k, lambda, surprise, points));
        }
        scored.Sort((a, b) => b.CompareTo(a));
        c.RawStrength = c.Items.Where(i => i.Kind == EvidenceKind.Pattern).Select(i => i.Surprise).OrderDescending().Take(3).Sum();
        double[] rank = [1.0, 0.8, 0.6];
        var patternEvidence = scored.Take(3).Select((v, i) => v * rank[i]).Sum();
        // Every function returns: a large file with no return instruction at all is unlikely to be this CPU.
        if (hasStrongReturn && !returnSeen && stats.ActiveBytes >= 16 * 1024) patternEvidence *= 0.5;

        // 2) Call targets must land on function starts of this CPU.
        double callEvidence = 0;
        if (arch.Calls.Count > 0)
        {
            var starts = new Lazy<FunctionStarts>(() => FunctionStarts.Build(arch, data, stats));
            foreach (var id in arch.Calls)
            {
                var check = CallLanding(CallDecoders.All[id], data, stats, phase, controlPositions, starts, image.BaseAddress);
                if (check == null) continue;
                c.Items.Add(check.Value.Item);
                var points = Math.Min(check.Value.Item.Surprise, CallCap);
                if (points > callEvidence)
                {
                    callEvidence = points;
                    if (check.Value.Base is { } b && c.BaseAddress == null && check.Value.Item.Surprise >= 8)
                    {
                        c.BaseAddress = b;
                        c.BaseAddressReason = $"call ไปตกที่จุดเริ่มฟังก์ชันมากที่สุดเมื่อวางไฟล์ที่ 0x{b:X}";
                    }
                }
            }
        }

        // 3) Layout rules.
        double structureEvidence = 0;
        foreach (var id in arch.Structures)
        {
            var hit = structures[id];
            if (hit == null || (hit.OnlyArch != null && hit.OnlyArch != arch.Id)) continue;
            var points = hit.Supporting ? hit.Points * Math.Min(1, (patternEvidence + CallWeight * callEvidence) / 15) : hit.Points;
            structureEvidence += points;
            c.Items.Add(new EvidenceItem(EvidenceKind.Structure, id, hit.Text, 1, 0, hit.Points, points));
            if (hit.BaseAddress != null && c.BaseAddress == null)
            {
                c.BaseAddress = hit.BaseAddress;
                c.BaseAddressReason = hit.Text;
            }
            if (hit.Variant != null) c.Variant ??= hit.Variant;
        }

        // 4) Container header (ELF / PE) states the CPU outright.
        double containerEvidence = 0;
        if (DeclaredMatches(image.DeclaredArchId, arch.Id))
        {
            containerEvidence = ContainerPoints;
            c.Items.Add(new EvidenceItem(EvidenceKind.Container, "header", $"{image.FormatName}: {image.DeclaredMachine}", 1, 0, ContainerPoints, ContainerPoints));
        }
        if (image.BaseAddress != null)
        {
            c.BaseAddress = image.BaseAddress;
            c.BaseAddressReason = $"จากไฟล์ {image.FormatName}";
        }

        // 5) Variant markers (information for the variant rule, no points).
        foreach (var m in arch.Markers)
        {
            var mc = CountByPhase(m.Pattern, data, stats, align);
            var k = mc[phase];
            var lambda = Baseline(m.Pattern, mc, phase, positions, freq, m.ForeignRate * stats.ActiveBytes / 1024.0);
            c.Items.Add(new EvidenceItem(EvidenceKind.Marker, m.Name, m.Pattern.Describe(), k, lambda, Stat.PoissonSurprise(k, lambda), 0));
        }

        // Real code shows several independent idioms. One lonely signal (a data table full of one 16-bit value,
        // a header-like byte run) is not enough to name a CPU.
        var strongPatterns = arch.Patterns.Where((p, i) => c.Items[i].Surprise >= 3 && c.Items[i].Points >= 1).ToList();
        // Every CPU has return instructions that look like common data words, so all returns together count once.
        var sources = strongPatterns.Count(p => p.Role != "return") + (strongPatterns.Any(p => p.Role == "return") ? 1 : 0)
                      + (callEvidence >= 6 ? 1 : 0)
                      + c.Items.Count(i => i.Kind == EvidenceKind.Structure && i.Points >= 15)
                      + (containerEvidence > 0 ? 2 : 0);
        // A long instruction (20+ fixed bits, not a return) that is massively over-represented corroborates itself.
        if (sources == 1 && strongPatterns.Count == 1 && strongPatterns[0].Role != "return" && strongPatterns[0].Pattern.FixedBits >= 20
            && c.Items[arch.Patterns.IndexOf(strongPatterns[0])].Surprise >= 20) sources = 2;
        c.Evidence = patternEvidence + CallWeight * callEvidence + structureEvidence + containerEvidence;
        if (sources < 2 && c.Evidence > UnknownThreshold - 1)
        {
            c.Items.Add(new EvidenceItem(EvidenceKind.Structure, "corroboration", "มีหลักฐานหนักแน่นเพียงแหล่งเดียว จึงยังไม่ยืนยันว่าเป็น CPU นี้", 0, 0, 0, -(c.Evidence - (UnknownThreshold - 1))));
            c.Evidence = UnknownThreshold - 1;
        }
        // Dumps normally start on an instruction boundary: an off-grid reading must clearly win to be believed.
        if (phase != 0) c.Evidence *= 0.85;
        return c;
    }

    /// <summary>
    /// Expected hit count if these bytes were not this CPU's code: the largest of the random-byte
    /// expectation, the hit rate at the other (misaligned) phases, and the rate measured in other CPUs' code.
    /// </summary>
    private static double Baseline(BytePattern pattern, long[] byPhase, int phase, long positions, double[] freq, double foreign)
    {
        var iid = positions * pattern.MatchProbability(freq);
        double other = 0;
        if (byPhase.Length > 1)
        {
            for (var ph = 0; ph < byPhase.Length; ph++)
                if (ph != phase) other += byPhase[ph];
            other /= byPhase.Length - 1;
        }
        return Math.Max(Math.Max(iid, other), foreign) * 1.25 + 0.1;
    }

    private static long[] CountByPhase(BytePattern pattern, byte[] data, ByteStats stats, int align)
    {
        var counts = new long[align];
        pattern.ForEachMatch(data, pos =>
        {
            if (stats.IsActive(pos)) counts[pos % align]++;
        });
        return counts;
    }

    private const int MaxCallSamples = 6000;

    /// <summary>
    /// A real call jumps to the first instruction of a function, which sits right after the previous
    /// function's return (or at a prologue). Bytes that only look like a call land anywhere. The baseline
    /// is measured on the same number of random positions of the same file. For absolute calls the load
    /// address is unknown, so every plausible base is tried for both the real and the random sample.
    /// </summary>
    private static (EvidenceItem Item, long? Base)? CallLanding(CallDecoder dec, byte[] data, ByteStats stats, int phase,
        ControlSampler control, Lazy<FunctionStarts> lazyStarts, long? knownBase)
    {
        var len = data.Length;
        var want = phase % dec.Align;
        var maxAbs = dec.Relative ? 0 : (1L << dec.Bits) - 1;
        bool Plausible(long t) => dec.Relative ? t >= 0 && t < len && stats.IsActive((int)t) : t != 0 && t != maxAbs;

        var targets = new List<long>();
        dec.Pattern.ForEachMatch(data, pos =>
        {
            if (pos % dec.Align != want || !stats.IsActive(pos) || pos + dec.Pattern.Length > len) return;
            var t = dec.Target(data, pos);
            if (Plausible(t)) targets.Add(t);
        });
        if (targets.Count < 12) return null;
        var starts = lazyStarts.Value;
        if (starts.Count == 0) return null;
        if (targets.Count > MaxCallSamples)
        {
            var step = (double)targets.Count / MaxCallSamples;
            targets = Enumerable.Range(0, MaxCallSamples).Select(i => targets[(int)(i * step)]).ToList();
        }
        var n = targets.Count;

        var pool = control.Positions(dec.Align, want);
        var rng = new Random(7919 * dec.Id.Length + want);
        var used = new HashSet<int>();
        var random = new List<long>(n);
        for (var attempts = 0; random.Count < n && attempts < n * 40 && used.Count < pool.Length; attempts++)
        {
            var pos = pool[rng.Next(pool.Length)];
            if (pos + dec.Pattern.Length > len || !used.Add(pos)) continue;
            var t = dec.Target(data, pos);
            if (Plausible(t)) random.Add(t);
        }
        if (random.Count < n / 2) return null;
        var scale = (double)n / random.Count;

        // Distinct targets only: code repeats itself, and one repeated value must not count a thousand times.
        var realSet = targets.Distinct().ToList();
        var randomSet = random.Distinct().ToList();
        int hits, randomHits;
        long? baseAddr = null;
        if (dec.Relative)
        {
            hits = realSet.Count(starts.IsStart);
            randomHits = randomSet.Count(starts.IsStart);
        }
        else
        {
            var bases = BaseCandidates(dec, targets, len, knownBase);
            (hits, var best) = BestBase(realSet, bases, starts);
            (randomHits, _) = BestBase(randomSet, bases, starts);
            baseAddr = best;
        }
        var nullRate = (randomHits + 0.5) / Math.Max(1, randomSet.Count);
        var expected = realSet.Count * nullRate;
        var surprise = Stat.PoissonSurprise(hits, expected * 1.5 + 1);
        var detail = $"{dec.Name}: {n:N0} ครั้ง ไปยัง {realSet.Count:N0} ปลายทาง, ตรงจุดเริ่มฟังก์ชัน {100.0 * hits / realSet.Count:0}% " +
                     $"(ตำแหน่งสุ่ม {100.0 * nullRate:0}%)" + (baseAddr is { } b ? $" เมื่อวางไฟล์ที่ 0x{b:X}" : "");
        var item = new EvidenceItem(EvidenceKind.CallReuse, $"call target ({dec.Name})", detail, hits, expected, surprise, CallWeight * Math.Min(surprise, CallCap));
        return (item, baseAddr);
    }

    private const int BaseSearchSample = 800;

    /// <summary>Coarse search on a sample of targets, then the three best placements are re-counted in full.</summary>
    private static (int Hits, long Base) BestBase(List<long> targets, List<long> bases, FunctionStarts starts)
    {
        var sample = targets.Count <= BaseSearchSample
            ? targets
            : Enumerable.Range(0, BaseSearchSample).Select(i => targets[(int)((long)i * targets.Count / BaseSearchSample)]).ToList();
        var shortlist = bases
            .Select(b =>
            {
                var hits = 0;
                foreach (var t in sample)
                    if (starts.IsStart(t - b)) hits++;
                return (Base: b, Hits: hits);
            })
            .OrderByDescending(x => x.Hits)
            .Take(3)
            .ToList();
        var best = (Hits: -1, Base: 0L);
        foreach (var (b, _) in shortlist)
        {
            var hits = 0;
            foreach (var t in targets)
                if (starts.IsStart(t - b)) hits++;
            if (hits > best.Hits) best = (hits, b);
        }
        return best;
    }

    private static List<long> BaseCandidates(CallDecoder dec, List<long> targets, int len, long? knownBase)
    {
        var set = new HashSet<long> { 0 };
        if (knownBase != null) set.Add(knownBase.Value);
        if (dec.Bits <= 16)
        {
            // Small address space: try every 256-byte aligned placement that maps some targets into the file.
            var min = targets.Min() - len;
            var max = targets.Max();
            var step = (max - min) / 0x100 > 2048 ? 0x400 : 0x100;
            for (var b = min & ~(long)(step - 1); b <= max; b += step) set.Add(b);
            set.Add(0x10000 - len);
        }
        else
        {
            foreach (var top in new[] { 1L << 16, 1L << 20, 1L << 24 }) if (top > len) set.Add(top - len);
            foreach (var region in targets.GroupBy(t => t & ~0xFFFFL).OrderByDescending(g => g.Count()).Take(6).Select(g => g.Key))
            {
                set.Add(region);
                set.Add(region - (len & ~0xFFFFL));
            }
        }
        return set.ToList();
    }

    /// <summary>Active, aligned positions of one file, cached per alignment/phase for baseline sampling.</summary>
    private sealed class ControlSampler(byte[] data, ByteStats stats)
    {
        private readonly Dictionary<(int, int), int[]> _cache = [];

        public int[] Positions(int align, int phase)
        {
            lock (_cache)
            {
                if (_cache.TryGetValue((align, phase), out var cached)) return cached;
                var list = new List<int>(data.Length / align);
                for (var p = phase; p < data.Length; p += align)
                    if (stats.IsActive(p)) list.Add(p);
                return _cache[(align, phase)] = list.ToArray();
            }
        }
    }

    /// <summary>ELF/PE headers name the CPU family; ARM and PowerPC headers do not say Thumb or VLE.</summary>
    private static bool DeclaredMatches(string? declared, string archId) => declared != null &&
        (declared == archId || (declared == "arm-le" && archId == "thumb") || (declared == "ppc-be" && archId == "ppc-vle"));

    /// <summary>
    /// The same instruction set in the other byte order matches the same bytes shifted by one: a file
    /// has one byte order, so the weaker twin keeps only a fraction of its points.
    /// </summary>
    private static void SuppressEndianTwins(List<Candidate> candidates)
    {
        foreach (var family in candidates.GroupBy(c => c.Arch.Family))
        {
            var byEndian = family.Where(c => c.Arch.Endian is "big" or "little").GroupBy(c => c.Arch.Endian).ToList();
            if (byEndian.Count < 2) continue;
            // Capped evidence can tie; the uncapped strength of the best patterns decides between byte orders.
            var winner = family.MaxBy(c => c.Evidence + 0.05 * c.RawStrength)!;
            foreach (var c in family.Where(c => c.Arch.Endian != winner.Arch.Endian && c.Evidence > 0))
            {
                c.Items.Add(new EvidenceItem(EvidenceKind.Structure, "byte order", $"{winner.Arch.Name} อธิบายไฟล์ได้ดีกว่า (byte order ตรงข้าม)", 0, 0, 0, -c.Evidence * 0.7));
                c.Evidence *= 0.3;
            }
        }
    }

    private static void AssignConfidence(List<Candidate> candidates)
    {
        candidates.Sort((a, b) => b.Evidence.CompareTo(a.Evidence));
        if (candidates.Count == 0 || candidates[0].Evidence < UnknownThreshold) return;
        var sumSq = candidates.Where(c => c.Evidence > 0).Sum(c => c.Evidence * c.Evidence);
        foreach (var c in candidates)
        {
            if (c.Evidence <= 0) continue;
            var share = c.Evidence * c.Evidence / sumSq;
            var saturation = 1 - Math.Exp(-c.Evidence / 10.0);
            c.Confidence = (int)Math.Round(100 * share * saturation);
        }
    }

    private static void ApplyVariant(Candidate c, FirmwareImage image)
    {
        double Marker(string variant) => c.Items.Where(i => i.Kind == EvidenceKind.Marker &&
            c.Arch.Markers.Any(m => m.Name == i.Name && m.Variant == variant) && i.Count >= 4).Select(i => i.Surprise).DefaultIfEmpty(0).Max();

        switch (c.Arch.VariantRule)
        {
            case "superh":
            {
                var sh2a = Marker("SH-2A");
                c.Variant = sh2a >= 6 ? "SH-2A" : "SH-2 / SH-2E";
                c.VariantReason = sh2a >= 6
                    ? "พบคำสั่งเฉพาะ SH-2A (rts/n, jsr/n, rtv/n) เช่น SH72531, SH7254x, SH7255x"
                    : "ไม่พบคำสั่งเฉพาะ SH-2A ลักษณะเป็น SH-2/SH-2E เช่น SH7055, SH7058, SH7059";
                c.GhidraLanguage = "SuperH:BE:32:SH-2A";
                c.GhidraNote = "ภาษา SH-2A ของ Ghidra รองรับคำสั่ง SH-2/SH-2E และ FPU ด้วย";
                break;
            }
            case "v850":
            {
                var rh = Marker("RH850");
                var e2 = Math.Max(Marker("E2"), c.Variant == "E2" ? 6 : 0);
                if (rh >= 6)
                {
                    c.Variant = "RH850 (G3/G4) หรือ V850E2M";
                    c.VariantReason = "พบคำสั่ง RH850/V850E2M (ldsr/stsr แบบ selID, syncp, eiret, feret)";
                    c.GhidraLanguage = "RH850:LE:32:default";
                    c.GhidraNote = "ต้องติดตั้ง RH850 extension (เช่น ZEEKRZERO/Ghidra-RH850 หรือ esaulenka v850e3) ถ้าไม่มีให้ใช้ V850:LE:32:default ชั่วคราว";
                }
                else if (e2 >= 6)
                {
                    c.Variant = "V850E2 / V850E2M";
                    c.VariantReason = "พบ jr/jarl แบบ disp32 ที่มีตั้งแต่ V850E2 ขึ้นไป";
                    c.GhidraLanguage = "V850:LE:32:default";
                }
                else
                {
                    c.Variant = "V850E1 / V850ES";
                    c.VariantReason = "ไม่พบคำสั่งของรุ่น E2/RH850";
                    c.GhidraLanguage = "V850:LE:32:default";
                }
                break;
            }
            case "m16c":
            {
                if (c.Variant == "R8C")
                {
                    c.VariantReason = "vector table ท้ายไฟล์ใช้แอดเดรส 16-bit (พื้นที่ 64 KB) แบบ R8C";
                    c.GhidraNote = "ใช้ M16C/60:LE:16:default ได้ (R8C ใช้ชุดคำสั่งเดียวกัน) หรือ R8C extension ถ้ามี";
                }
                else if (c.Variant == "M16C")
                {
                    c.VariantReason = "vector table ท้ายไฟล์ใช้แอดเดรส 20-bit แบบ M16C";
                }
                else
                {
                    c.Variant = "M16C/60 หรือ R8C";
                    c.VariantReason = "ไม่พบ fixed vector table ท้ายไฟล์ จึงแยก R8C/M16C ไม่ได้";
                }
                c.GhidraLanguage = "M16C/60:LE:16:default";
                break;
            }
        }

        if (c.GhidraLanguage == null)
            c.GhidraNote ??= $"Ghidra ยังไม่มีภาษานี้ในตัว ใช้ IDA processor \"{c.Arch.Ida}\" หรือหา Ghidra extension";
        if (DeclaredMatches(image.DeclaredArchId, c.Arch.Id))
            c.VariantReason ??= $"ระบุใน header ของไฟล์ ({image.DeclaredMachine})";
    }
}

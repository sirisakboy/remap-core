using System.Globalization;
using System.Text;
using System.Text.Json;
using EcuArchId;

// Developer tools for the signature database.
//   calibrate <corpusDir> <labels.json> <out calibration.json>
//   eval      <corpusDir> <labels.json> <calibration.json> <out report.md>
//   mine      <corpusDir> <labels.json> <corpusName> [top]
// Each corpus file is split in two: calibration only reads the first half, evaluation only the second.

Console.OutputEncoding = Encoding.UTF8;
CultureInfo.DefaultThreadCurrentCulture = CultureInfo.InvariantCulture;
if (args.Length < 3)
{
    Console.WriteLine("usage: calibrate|eval|mine ...");
    return 1;
}

var corpusDir = args[1];
var labels = JsonSerializer.Deserialize<Dictionary<string, JsonElement>>(File.ReadAllText(args[2]))!
    .Where(kv => kv.Value.ValueKind == JsonValueKind.Array)
    .ToDictionary(kv => kv.Key, kv => kv.Value.EnumerateArray().Select(e => e.GetString()!).ToList());
var files = Directory.EnumerateFiles(corpusDir, "*.bin")
    .Select(f => (Name: Path.GetFileNameWithoutExtension(f), Path: f))
    .Where(f => labels.ContainsKey(f.Name))
    .OrderBy(f => f.Name, StringComparer.Ordinal)
    .ToList();

byte[] FirstHalf(string path) { var d = File.ReadAllBytes(path); return d[..(d.Length / 2)]; }
byte[] SecondHalf(string path) { var d = File.ReadAllBytes(path); return d[(d.Length / 2)..]; }

switch (args[0])
{
    case "calibrate": return Calibrate(args[3]);
    case "eval": return Evaluate(args[3], args[4]);
    case "mine": return Mine(args[3], args.Length > 4 ? int.Parse(args[4], CultureInfo.InvariantCulture) : 25);
    default:
        Console.WriteLine("unknown command");
        return 1;
}

int Calibrate(string outPath)
{
    var db = SignatureDb.BuiltIn;
    var cal = new Calibration
    {
        Generated = DateTime.UtcNow.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture),
        Corpus = "airbus-seclab/cpu_rec corpus (Apache-2.0), first half of each file",
    };
    foreach (var (name, path) in files)
    {
        var data = FirstHalf(path);
        var stats = new ByteStats(data);
        var kb = stats.ActiveBytes / 1024.0;
        if (kb < 4) continue;
        foreach (var arch in db.Architectures)
        {
            var own = labels[name].Contains(arch.Id);
            foreach (var p in arch.Patterns.Concat(arch.Markers))
            {
                long k = 0;
                p.Pattern.ForEachMatch(data, pos => { if (pos % arch.Align == 0 && stats.IsActive(pos)) k++; });
                var rate = k / kb;
                var key = SignatureDb.Key(arch, p);
                if (!cal.Foreign.TryGetValue(key, out var e)) cal.Foreign[key] = e = new Calibration.Entry();
                if (own) e.OwnRate = Math.Max(e.OwnRate, rate);
                else if (rate > e.Rate) { e.Rate = Math.Round(rate, 4); e.Source = name; }
            }
        }
        Console.WriteLine($"calibrated with {name} ({kb:0} KB)");
    }
    cal.Save(outPath);
    Console.WriteLine($"wrote {cal.Foreign.Count} entries to {outPath}");
    foreach (var (key, e) in cal.Foreign.Where(kv => kv.Value.OwnRate > 0).OrderBy(kv => kv.Value.OwnRate / (kv.Value.Rate + 0.01)).Take(25))
        Console.WriteLine($"  weak: {key,-55} own {e.OwnRate,7:0.00}/KB  foreign {e.Rate,7:0.00}/KB ({e.Source})");
    return 0;
}

int Evaluate(string calibrationPath, string reportPath)
{
    SignatureDb db;
    using (var s = typeof(SignatureDb).Assembly.GetManifestResourceStream("EcuArchId.signatures.json")!)
        db = SignatureDb.Load(s);
    db.ApplyCalibration(Calibration.Load(calibrationPath));
    var analyzer = new Analyzer(db);
    int[] chunkKb = [8, 32, 128];

    var rows = new List<(string Corpus, string Expected, int ChunkKb, string Predicted, int Confidence)>();
    foreach (var (name, path) in files)
    {
        var data = SecondHalf(path);
        var expected = labels[name].Count > 0 ? labels[name][0] : "unknown";
        foreach (var kb in chunkKb)
        {
            var size = kb * 1024;
            if (data.Length < size) continue;
            var chunks = Math.Min(6, data.Length / size);
            for (var c = 0; c < chunks; c++)
            {
                var chunk = data.AsSpan(c * size, size).ToArray();
                var r = analyzer.Analyze(chunk, $"{name}#{c}");
                rows.Add((name, expected, kb, r.Best?.Arch.Id ?? "unknown", r.Best?.Confidence ?? 0));
                var dump = Environment.GetEnvironmentVariable("ECUARCHID_DUMP_MISSES");
                if (dump != null && expected != "unknown" && !labels[name].Contains(r.Best?.Arch.Id ?? "unknown"))
                {
                    Directory.CreateDirectory(dump);
                    File.WriteAllBytes(Path.Combine(dump, $"{name}_{kb}k_{c}.bin"), chunk);
                }
            }
        }
    }

    bool Correct((string Corpus, string Expected, int ChunkKb, string Predicted, int Confidence) r) =>
        r.Expected == r.Predicted || (r.Expected != "unknown" && labels[r.Corpus].Contains(r.Predicted));

    var sb = new StringBuilder();
    sb.AppendLine("# Accuracy on held-out reference code");
    sb.AppendLine();
    sb.AppendLine($"Generated {DateTime.UtcNow:yyyy-MM-dd} from the second half of each cpu_rec corpus file (the half never used for calibration).");
    sb.AppendLine("Each file is cut into chunks of 8 KB, 32 KB and 128 KB (up to 6 chunks per size) and every chunk is analysed on its own.");
    sb.AppendLine();
    sb.AppendLine("| Corpus | Expected | 8 KB | 32 KB | 128 KB |");
    sb.AppendLine("|:-|:-|:-|:-|:-|");
    foreach (var g in rows.GroupBy(r => r.Corpus))
    {
        string Cell(int kb)
        {
            var sel = g.Where(r => r.ChunkKb == kb).ToList();
            return sel.Count == 0 ? "-" : $"{sel.Count(Correct)}/{sel.Count}";
        }
        sb.AppendLine($"| {g.Key} | {g.First().Expected} | {Cell(8)} | {Cell(32)} | {Cell(128)} |");
    }
    var known = rows.Where(r => r.Expected != "unknown").ToList();
    var unknown = rows.Where(r => r.Expected == "unknown").ToList();
    sb.AppendLine();
    foreach (var kb in chunkKb)
    {
        var sel = known.Where(r => r.ChunkKb == kb).ToList();
        if (sel.Count > 0) sb.AppendLine($"- Supported CPUs, {kb} KB chunks: **{100.0 * sel.Count(Correct) / sel.Count:0.0}%** correct ({sel.Count(Correct)}/{sel.Count})");
    }
    if (unknown.Count > 0)
        sb.AppendLine($"- CPUs not in the database: answered \"unknown\" in {unknown.Count(r => r.Predicted == "unknown")}/{unknown.Count} chunks");
    sb.AppendLine();
    sb.AppendLine("## Reported confidence vs. observed accuracy (supported CPUs)");
    sb.AppendLine();
    sb.AppendLine("| Reported confidence | Chunks | Correct |");
    sb.AppendLine("|:-|:-|:-|");
    foreach (var (lo, hi) in new[] { (90, 101), (75, 90), (50, 75), (25, 50), (1, 25), (0, 1) })
    {
        var sel = known.Where(r => r.Confidence >= lo && r.Confidence < hi).ToList();
        if (sel.Count == 0) continue;
        var label = lo == 0 ? "unknown" : $"{lo}-{Math.Min(hi, 100)}%";
        sb.AppendLine($"| {label} | {sel.Count} | {100.0 * sel.Count(Correct) / sel.Count:0.0}% |");
    }
    sb.AppendLine();
    sb.AppendLine("## Mistakes");
    sb.AppendLine();
    foreach (var g in rows.Where(r => !Correct(r)).GroupBy(r => (r.Corpus, r.Predicted)).OrderByDescending(g => g.Count()))
        sb.AppendLine($"- {g.Key.Corpus} read as {g.Key.Predicted}: {g.Count()} chunk(s), sizes {string.Join(", ", g.Select(r => r.ChunkKb + " KB").Distinct())}, confidence up to {g.Max(r => r.Confidence)}%");
    File.WriteAllText(reportPath, sb.ToString());
    Console.WriteLine(sb.ToString());
    return 0;
}

int Mine(string corpusName, int top)
{
    // Byte sequences that are frequent in one CPU's code and rare in all others (aligned to that CPU's grid).
    var target = files.First(f => f.Name == corpusName);
    var archId = labels[corpusName].FirstOrDefault();
    var align = archId != null ? SignatureDb.BuiltIn.Find(archId)?.Align ?? 1 : 1;
    var lengths = align == 4 ? new[] { 4 } : align == 2 ? new[] { 2, 4 } : new[] { 2, 3 };
    foreach (var n in lengths)
    {
        var own = Count(FirstHalf(target.Path), n, align);
        var ownKb = FirstHalf(target.Path).Length / 1024.0;
        var candidates = own.Where(kv => kv.Value / ownKb >= 0.25 && !Boring(kv.Key, n)).OrderByDescending(kv => kv.Value).Take(400)
            .ToDictionary(kv => kv.Key, kv => kv.Value / ownKb);
        var foreign = candidates.Keys.ToDictionary(k => k, _ => 0.0);
        var foreignSrc = candidates.Keys.ToDictionary(k => k, _ => "");
        foreach (var (name, path) in files)
        {
            if (labels[name].Intersect(labels[corpusName]).Any() || name == corpusName) continue;
            var d = FirstHalf(path);
            var kb = d.Length / 1024.0;
            var counts = Count(d, n, align, candidates.Keys.ToHashSet());
            foreach (var (k, c) in counts)
                if (c / kb > foreign[k]) { foreign[k] = c / kb; foreignSrc[k] = name; }
        }
        Console.WriteLine($"== {corpusName}: {n}-byte sequences (align {align})");
        foreach (var (k, rate) in candidates.OrderByDescending(kv => kv.Value / (foreign[kv.Key] + 0.02)).Take(top))
            Console.WriteLine($"  {Hex(k, n),-12} own {rate,6:0.00}/KB  foreign {foreign[k],6:0.00}/KB ({foreignSrc[k]})  ratio {rate / (foreign[k] + 0.02),6:0.0}");
    }
    return 0;
}

static Dictionary<ulong, int> Count(byte[] d, int n, int align, HashSet<ulong>? only = null)
{
    var counts = new Dictionary<ulong, int>();
    for (var i = 0; i + n <= d.Length; i += align)
    {
        ulong k = 0;
        for (var j = 0; j < n; j++) k = (k << 8) | d[i + j];
        if (only != null && !only.Contains(k)) continue;
        counts[k] = counts.GetValueOrDefault(k) + 1;
    }
    return counts;
}

static bool Boring(ulong k, int n)
{
    var bytes = Enumerable.Range(0, n).Select(i => (byte)(k >> (8 * (n - 1 - i)))).ToArray();
    return bytes.All(b => b is 0x00 or 0xFF) || bytes.Distinct().Count() == 1 || bytes.All(b => b is >= 0x20 and < 0x7F);
}

static string Hex(ulong k, int n) => string.Concat(Enumerable.Range(0, n).Select(i => ((byte)(k >> (8 * (n - 1 - i)))).ToString("X2", CultureInfo.InvariantCulture)));

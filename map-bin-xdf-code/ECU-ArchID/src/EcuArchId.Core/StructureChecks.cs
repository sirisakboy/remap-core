using System.Buffers.Binary;

namespace EcuArchId;

/// <summary>A layout rule that matched (vector table, boot header, address constants).</summary>
public sealed record StructureHit(double Points, string Text, long? BaseAddress = null, string? Variant = null)
{
    /// <summary>When set, only this architecture id receives the points (e.g. ARM little vs big endian).</summary>
    public string? OnlyArch { get; init; }

    /// <summary>Weak layouts that random data can imitate: they only add points when the instructions agree.</summary>
    public bool Supporting { get; init; }
}

/// <summary>
/// Checks for CPU-specific layouts: reset/exception vector tables, boot headers and typical address constants.
/// Each check returns null when the layout is absent.
/// </summary>
public static class StructureChecks
{
    private static uint Be32(byte[] d, int p) => BinaryPrimitives.ReadUInt32BigEndian(d.AsSpan(p));
    private static uint Le32(byte[] d, int p) => BinaryPrimitives.ReadUInt32LittleEndian(d.AsSpan(p));
    private static ushort Le16(byte[] d, int p) => BinaryPrimitives.ReadUInt16LittleEndian(d.AsSpan(p));
    private static ushort Be16(byte[] d, int p) => BinaryPrimitives.ReadUInt16BigEndian(d.AsSpan(p));

    public static readonly IReadOnlyDictionary<string, Func<byte[], ByteStats, StructureHit?>> All =
        new Dictionary<string, Func<byte[], ByteStats, StructureHit?>>
        {
            ["superh-vectors"] = SuperH,
            ["v850-vectors"] = V850,
            ["ppc-vectors"] = PowerPcVectors,
            ["ppc-rchw"] = PowerPcRchw,
            ["tricore-bmhd"] = TriCoreBmhd,
            ["tricore-addresses"] = TriCoreAddresses,
            ["c166-vectors"] = C166,
            ["m16c-fixed-vectors"] = M16CFixedVectors,
            ["moto8-vectors"] = Motorola8Vectors,
            ["i8051-vectors"] = I8051,
            ["m68k-vectors"] = M68k,
            ["arm-vectors"] = ArmVectors,
            ["cortexm-vectors"] = CortexM,
        };

    private static StructureHit? SuperH(byte[] d, ByteStats s)
    {
        if (d.Length < 64) return null;
        uint pc = Be32(d, 0), sp = Be32(d, 4), pc2 = Be32(d, 8), sp2 = Be32(d, 12);
        if (pc == 0 || pc % 2 != 0 || pc >= 0x0400_0000) return null;
        if ((sp & 0xFFF0_0000) != 0xFFF0_0000 || sp % 4 != 0) return null; // on-chip RAM at the top of the map
        var points = 22.0;
        if ((pc2 == pc && sp2 == sp) || (pc2 == 0 && sp2 == 0) || (pc2 < 0x0400_0000 && (sp2 & 0xFFF0_0000) == 0xFFF0_0000)) points += 6;
        var handlers = 0;
        for (var i = 4; i < 16; i++)
        {
            var v = Be32(d, i * 4);
            if (v != 0 && v % 2 == 0 && v < 0x0400_0000) handlers++;
        }
        if (handlers >= 6) points += 6;
        return new StructureHit(points, $"Vector table แบบ SuperH: Reset PC=0x{pc:X8}, SP=0x{sp:X8}", pc < d.Length ? 0 : null);
    }

    private static StructureHit? V850(byte[] d, ByteStats s)
    {
        if (d.Length < 0x100) return null;
        int jr22 = 0, jr32 = 0, mov = 0;
        for (var off = 0; off < 0x100; off += 0x10)
        {
            var h = Le16(d, off);
            if ((h & 0xFFC0) == 0x0780) jr22++;
            else if (h == 0x02E0) jr32++;
            else if ((h & 0xFFE0) == 0x0620 && (Le16(d, off + 6) & 0xFFE0) == 0x0060) mov++;
        }
        var first = Le16(d, 0);
        var resetOk = (first & 0xFFC0) == 0x0780 || first == 0x02E0 || (first & 0xFFE0) == 0x0620;
        var total = jr22 + jr32 + mov;
        if (!resetOk || total < 4) return null;
        var form = jr32 > jr22 ? "jr disp32 (V850E2 / RH850)" : "jr disp22 (V850E1/ES และรุ่นใหม่)";
        return new StructureHit(14 + 1.5 * total, $"Exception vector table แบบ V850/RH850 ทุก 0x10 ไบต์ ({total}/16 ช่อง ใช้ {form})",
            0, jr32 > jr22 ? "E2" : "E1");
    }

    private static StructureHit? PowerPcVectors(byte[] d, ByteStats s)
    {
        if (d.Length < 0x1000) return null;
        var ok = 0;
        foreach (var off in new[] { 0x100, 0x200, 0x300, 0x400, 0x500, 0x600, 0x700, 0x800, 0x900, 0xC00 })
        {
            var w = Be32(d, off);
            var op = w >> 26;
            if (op == 18 /* b/ba */ || (w & 0xFFFF0000) == 0x94210000 /* stwu r1 */ || (w & 0xFC0007FE) == 0x7C0003A6 /* mtspr */
                || (w & 0xFC0007FE) == 0x7C0002A6 /* mfspr */ || w == 0x60000000)
                ok++;
        }
        return ok >= 5 ? new StructureHit(10 + 2.0 * ok, $"Exception vectors แบบ PowerPC ที่ 0x100, 0x200, … ({ok}/10 ช่องเป็นคำสั่ง)", 0) : null;
    }

    private static StructureHit? PowerPcRchw(byte[] d, ByteStats s)
    {
        foreach (var off in new[] { 0x0, 0x4000, 0x8000, 0xC000, 0x10000, 0x18000, 0x1C000, 0x20000, 0x30000, 0x40000, 0x60000, 0x80000 })
        {
            if (off + 8 > d.Length) break;
            if (d[off + 1] == 0x5A && (d[off] & 0xF8) == 0 && d[off + 2] == 0 && d[off + 3] == 0)
            {
                var start = Be32(d, off + 4);
                if (start == 0 || start % 2 != 0 || start > 0x0100_0000) continue;
                var vle = (d[off] & 0x01) != 0;
                return new StructureHit(24, $"MPC55xx/56xx boot header (RCHW 0x{d[off]:X2}5A) ที่ 0x{off:X}, start 0x{start:X8}{(vle ? ", โหมด VLE" : "")}",
                    0, vle ? "VLE" : "BookE") { OnlyArch = vle ? "ppc-vle" : "ppc-be" };
            }
            if (Be16(d, off) == 0x5AA5)
                return new StructureHit(20, $"MPC57xx boot header (0x5AA5) ที่ 0x{off:X}", null, "VLE") { OnlyArch = "ppc-vle" };
        }
        return null;
    }

    private static bool TriCoreAddress(uint v) =>
        v is >= 0x8000_0000 and < 0x8100_0000 or >= 0xA000_0000 and < 0xA100_0000;

    private static StructureHit? TriCoreBmhd(byte[] d, ByteStats s)
    {
        // Documented header positions inside a program-flash dump (TC2xx BMHD0..3 and the TC3xx layout at the start).
        foreach (var p in new[] { 0x0, 0x4, 0xFFE4, 0x1FFE4, 0x20004 })
        {
            if (p + 32 > d.Length || d[p + 2] != 0x59 || d[p + 3] != 0xB3) continue; // BMHDID 0xB359 in the upper half-word
            // AURIX TC3xx: BMI_BMHDID then STAD; TC2xx: STADABM then BMI_BMHDID.
            var tc3 = p + 8 <= d.Length && TriCoreAddress(Le32(d, p + 4));
            var tc2 = p >= 4 && TriCoreAddress(Le32(d, p - 4));
            if (!tc3 && !tc2) continue;
            var stad = tc3 ? Le32(d, p + 4) : Le32(d, p - 4);
            if ((stad & 1) != 0) continue; // instructions are half-word aligned
            return new StructureHit(30, $"AURIX Boot Mode Header (BMHDID 0xB359) ที่ 0x{p:X}, start 0x{stad:X8}",
                (long)(stad & 0xFFF0_0000), tc3 ? "TC3xx" : "TC2xx");
        }
        return null;
    }

    private static StructureHit? TriCoreAddresses(byte[] d, ByteStats s)
    {
        long hits = 0, positions = 0;
        for (var p = 0; p + 4 <= d.Length; p += 4)
        {
            if (!s.IsActive(p)) continue;
            positions++;
            var v = Le32(d, p);
            if (TriCoreAddress(v) && (v & 1) == 0) hits++;
        }
        if (positions == 0) return null;
        // A random word qualifies when its top byte is 0x80/0xA0 and its lowest byte is even.
        var f = s.ByteFrequency;
        double even = 0;
        for (var b = 0; b < 256; b += 2) even += f[b];
        var expected = positions * (f[0x80] + f[0xA0]) * even;
        var surprise = Stat.PoissonSurprise(hits, expected * 1.5 + 1);
        if (surprise < 8) return null;
        return new StructureHit(Math.Min(12, surprise / 3), $"พบค่า address แบบ TriCore (0x80xxxxxx/0xA0xxxxxx) {hits:N0} จุด (ถ้าสุ่มควรเจอ ~{expected:0})") { Supporting = true };
    }

    private static StructureHit? C166(byte[] d, ByteStats s)
    {
        if (d.Length < 0x200 || d[0] != 0xFA) return null;
        var jmps = 0;
        for (var off = 0; off < 0x200; off += 4)
            if (d[off] == 0xFA && d[off + 1] < 0x40) jmps++;
        return jmps >= 4 ? new StructureHit(14 + Math.Min(14, jmps), $"Vector table แบบ C166 (jmps seg,addr) {jmps} ช่องใน 0x200 ไบต์แรก", 0) : null;
    }

    private static StructureHit? M16CFixedVectors(byte[] d, ByteStats s)
    {
        if (d.Length < 0x1000) return null;
        var len = d.Length;
        string? best = null;
        var bestValid = 0;
        long bestBase = 0;
        foreach (var (name, top) in new[] { ("R8C", 0x10000L), ("M16C", 0x100000L) })
        {
            if (len > top) continue;
            var baseAddr = top - len;
            var valid = 0;
            for (var i = 0; i < 9; i++)
            {
                var o = len - 36 + i * 4;
                var addr = d[o] | (d[o + 1] << 8) | (d[o + 2] << 16);
                if (addr == 0xFFFFFF || addr == 0) continue;
                if (addr >= baseAddr && addr < top) valid++;
            }
            var reset = len - 4;
            var resetAddr = d[reset] | (d[reset + 1] << 8) | (d[reset + 2] << 16);
            if (resetAddr < baseAddr || resetAddr >= top) valid = 0;
            if (valid > bestValid) { bestValid = valid; best = name; bestBase = baseAddr; }
        }
        if (best == null || bestValid < 5) return null;
        return new StructureHit(14 + 2.0 * bestValid,
            $"Fixed vector table แบบ {best} ที่ท้ายไฟล์ ({bestValid}/9 ช่องชี้เข้าไปในไฟล์ เมื่อวางไฟล์ที่ 0x{bestBase:X})",
            bestBase, best);
    }

    private static StructureHit? Motorola8Vectors(byte[] d, ByteStats s)
    {
        if (d.Length < 0x1000) return null;
        var len = d.Length;
        var window = Math.Min(len, 0x10000);
        var low = 0x10000 - window;
        int valid = 0, total = 0, ascii = 0;
        var distinct = new HashSet<int>();
        for (var o = len - 64; o < len; o += 2)
        {
            var v = Be16(d, o);
            if (v == 0xFFFF) continue;
            total++;
            if (d[o] is >= 0x20 and < 0x7F && d[o + 1] is >= 0x20 and < 0x7F) ascii++;
            if (v >= Math.Max(low, 0x4000) && v < 0xFFC0) { valid++; distinct.Add(v); }
        }
        // Text such as "ab" also reads as 0x6162: reject printable tails, and require the usual shared default handler.
        if (total < 8 || valid < total * 0.85 || ascii > total / 3 || distinct.Count > valid - 2) return null;
        if (Be16(d, len - 2) < Math.Max(Math.Max(low, 0x4000), 0x8000)) return null;
        return new StructureHit(12 + Math.Min(8, valid / 3.0),
            $"Vector table 16-bit big endian ที่ท้ายไฟล์ ({valid}/{total} ช่องชี้ไป 0x{Math.Max(low, 0x4000):X4}-0xFFFF, reset 0x{Be16(d, len - 2):X4})",
            len <= 0x10000 ? 0x10000 - len : null) { Supporting = true };
    }

    private static StructureHit? I8051(byte[] d, ByteStats s)
    {
        if (d.Length < 0x40 || d[0] != 0x02) return null;
        var target = (d[1] << 8) | d[2];
        if (target >= d.Length && target >= 0x10000) return null;
        var ok = 0;
        foreach (var v in new[] { 0x03, 0x0B, 0x13, 0x1B, 0x23, 0x2B })
            if (d[v] is 0x02 or 0x32 or 0xFF or 0x00) ok++;
        return ok >= 4 ? new StructureHit(18, $"Reset/interrupt vectors แบบ 8051: LJMP 0x{target:X4} ที่ 0x0000 และ {ok}/6 ช่อง interrupt", 0) { Supporting = true } : null;
    }

    private static StructureHit? M68k(byte[] d, ByteStats s)
    {
        if (d.Length < 0x400) return null;
        uint ssp = Be32(d, 0), pc = Be32(d, 4);
        if (ssp == 0 || ssp % 2 != 0 || pc == 0 || pc % 2 != 0 || pc >= 0x0100_0000 || ssp == 0xFFFFFFFF) return null;
        var handlers = new List<uint>();
        for (var i = 2; i < 12; i++)
        {
            var v = Be32(d, i * 4);
            if (v != 0 && v % 2 == 0 && v < 0x0100_0000) handlers.Add(v);
        }
        // Real tables share a default handler or keep handlers close together.
        if (handlers.Count < 8 || (handlers.Distinct().Count() > 7 && handlers.Max() - handlers.Min() > 0x4_0000)) return null;
        return new StructureHit(20, $"Vector table แบบ 68000/CPU32: SSP=0x{ssp:X8}, Reset PC=0x{pc:X8} ({handlers.Count}/10 handlers)", pc < d.Length ? 0 : null) { Supporting = true };
    }

    private static StructureHit? ArmVectors(byte[] d, ByteStats s)
    {
        if (d.Length < 64) return null;
        int le = 0, be = 0;
        for (var i = 0; i < 8; i++)
        {
            uint l = Le32(d, i * 4), b = Be32(d, i * 4);
            if ((l & 0xFFFFF000) == 0xE59FF000 || (l & 0xFF000000) == 0xEA000000) le++;
            if ((b & 0xFFFFF000) == 0xE59FF000 || (b & 0xFF000000) == 0xEA000000) be++;
        }
        if (Math.Max(le, be) < 6) return null;
        return new StructureHit(22, $"Exception vector table แบบ ARM (ldr pc / b) {Math.Max(le, be)}/8 ช่อง ({(le >= be ? "little" : "big")} endian)", 0, le >= be ? "LE" : "BE") { OnlyArch = le >= be ? "arm-le" : "arm-be" };
    }

    private static StructureHit? CortexM(byte[] d, ByteStats s)
    {
        if (d.Length < 64) return null;
        uint sp = Le32(d, 0), reset = Le32(d, 4);
        var spOk = sp % 4 == 0 && (sp is >= 0x1FFE_0000 and <= 0x2020_0000 or >= 0x1000_0000 and <= 0x1010_0000 or >= 0x0020_0000 and <= 0x0030_0000 or >= 0x2400_0000 and <= 0x2410_0000);
        if (!spOk || (reset & 1) == 0 || reset >= 0x2000_0000) return null;
        var ok = 0;
        for (var i = 2; i < 7; i++)
        {
            var v = Le32(d, i * 4);
            if (v == 0 || ((v & 1) == 1 && (v & 0xFF00_0000) == (reset & 0xFF00_0000))) ok++;
        }
        if (ok < 4) return null;
        var baseAddr = reset & 0xFF00_0000;
        return new StructureHit(26, $"Vector table แบบ ARM Cortex-M: SP=0x{sp:X8}, Reset=0x{reset:X8} (Thumb)", baseAddr);
    }
}

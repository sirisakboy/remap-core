using System.Buffers.Binary;
using System.Globalization;
using System.Text;

namespace EcuArchId;

public enum ImageKind { RawBinary, Elf, IntelHex, MotorolaSRecord, WindowsExecutable, WinOlsProject, Archive, Text, Empty }

/// <summary>A firmware file reduced to the bytes worth scanning, plus what the container told us.</summary>
public sealed class FirmwareImage
{
    public required byte[] Data { get; init; }
    public required ImageKind Kind { get; init; }
    public required string FormatName { get; init; }
    public string? FormatDetail { get; init; }

    /// <summary>Load address of Data[0] when the container states it (HEX, S-record, ELF).</summary>
    public long? BaseAddress { get; init; }

    /// <summary>Architecture id stated by the container header (ELF e_machine, PE machine).</summary>
    public string? DeclaredArchId { get; init; }
    public string? DeclaredMachine { get; init; }

    /// <summary>False for containers that are not firmware at all (WinOLS project, archive, text).</summary>
    public bool IsFirmwareLike => Kind is ImageKind.RawBinary or ImageKind.Elf or ImageKind.IntelHex or ImageKind.MotorolaSRecord or ImageKind.WindowsExecutable;

    public static FirmwareImage Load(string path) => FromBytes(File.ReadAllBytes(path));

    public static FirmwareImage FromBytes(byte[] raw)
    {
        if (raw.Length == 0)
            return new FirmwareImage { Data = raw, Kind = ImageKind.Empty, FormatName = "ไฟล์ว่าง" };

        if (raw.Length >= 52 && raw[0] == 0x7F && raw[1] == (byte)'E' && raw[2] == (byte)'L' && raw[3] == (byte)'F')
            return Elf.Parse(raw);

        if (raw.Length >= 64 && raw[0] == (byte)'M' && raw[1] == (byte)'Z')
        {
            var pe = BinaryPrimitives.ReadInt32LittleEndian(raw.AsSpan(0x3C));
            if (pe > 0 && pe + 6 < raw.Length && raw[pe] == (byte)'P' && raw[pe + 1] == (byte)'E' && raw[pe + 2] == 0 && raw[pe + 3] == 0)
            {
                var machine = BinaryPrimitives.ReadUInt16LittleEndian(raw.AsSpan(pe + 4));
                var (arch, name) = machine switch
                {
                    0x014C => ("x86", "x86 (32-bit)"),
                    0x8664 => ("x86", "x64"),
                    0x01C0 or 0x01C2 or 0x01C4 => ("thumb", "ARM"),
                    0xAA64 => ("aarch64", "ARM64"),
                    _ => ((string?)null, $"machine 0x{machine:X4}"),
                };
                return new FirmwareImage
                {
                    Data = raw, Kind = ImageKind.WindowsExecutable, FormatName = "Windows executable (PE)",
                    FormatDetail = $"โปรแกรม/DLL ของ Windows ({name}) ไม่ใช่เฟิร์มแวร์ ECU", DeclaredArchId = arch, DeclaredMachine = name,
                };
            }
        }

        if (raw.Length >= 16 && Encoding.ASCII.GetString(raw, 4, 11) == "WinOLS File")
            return new FirmwareImage
            {
                Data = raw, Kind = ImageKind.WinOlsProject, FormatName = "WinOLS project / map pack",
                FormatDetail = "ไฟล์ของโปรแกรม WinOLS (.kp/.ols) ไม่ใช่ไฟล์เฟิร์มแวร์ที่อ่านจากกล่อง ให้ใช้ไฟล์ .bin ที่ export ออกมา",
            };

        var archive = DetectArchive(raw);
        if (archive != null)
            return new FirmwareImage { Data = raw, Kind = ImageKind.Archive, FormatName = archive, FormatDetail = "ไฟล์บีบอัด ให้แตกไฟล์ก่อนแล้วตรวจไฟล์ข้างใน" };

        if (LooksLikeText(raw))
        {
            var text = Encoding.ASCII.GetString(raw);
            var hex = IntelHex.TryParse(text);
            if (hex != null) return hex;
            var srec = SRecord.TryParse(text);
            if (srec != null) return srec;
            return new FirmwareImage { Data = raw, Kind = ImageKind.Text, FormatName = "Text file", FormatDetail = "ไฟล์ข้อความ ไม่ใช่เฟิร์มแวร์" };
        }

        return new FirmwareImage { Data = raw, Kind = ImageKind.RawBinary, FormatName = "Raw binary (flash dump)" };
    }

    private static string? DetectArchive(byte[] b)
    {
        if (b.Length < 6) return null;
        if (b[0] == 'P' && b[1] == 'K' && b[2] == 3 && b[3] == 4) return "ZIP archive";
        if (b[0] == 'R' && b[1] == 'a' && b[2] == 'r' && b[3] == '!') return "RAR archive";
        if (b[0] == '7' && b[1] == 'z' && b[2] == 0xBC && b[3] == 0xAF) return "7-Zip archive";
        if (b[0] == 0x1F && b[1] == 0x8B) return "GZIP archive";
        if (b[0] == 0xFD && b[1] == '7' && b[2] == 'z' && b[3] == 'X' && b[4] == 'Z') return "XZ archive";
        return null;
    }

    private static bool LooksLikeText(byte[] raw)
    {
        var n = Math.Min(raw.Length, 4096);
        var printable = 0;
        for (var i = 0; i < n; i++)
        {
            var c = raw[i];
            if (c is (>= 0x20 and < 0x7F) or (byte)'\r' or (byte)'\n' or (byte)'\t') printable++;
            else if (c == 0) return false;
        }
        return printable >= n * 0.97;
    }

    /// <summary>Builds one flat image from address/data records, filling holes with 0xFF.</summary>
    internal static FirmwareImage FromRecords(List<(long Address, byte[] Data)> records, ImageKind kind, string name)
    {
        records.Sort((a, b) => a.Address.CompareTo(b.Address));
        var min = records[0].Address;
        var max = records.Max(r => r.Address + r.Data.Length);
        const long maxSpan = 64L << 20;
        if (max - min <= maxSpan)
        {
            var image = new byte[max - min];
            Array.Fill(image, (byte)0xFF);
            foreach (var (address, data) in records) data.CopyTo(image, address - min);
            return new FirmwareImage
            {
                Data = image, Kind = kind, FormatName = name, BaseAddress = min,
                FormatDetail = $"ช่วงแอดเดรส 0x{min:X} - 0x{max - 1:X} ({records.Count:N0} records)",
            };
        }
        // Widely separated regions: keep them back to back so every byte is still scanned.
        using var ms = new MemoryStream();
        foreach (var (_, data) in records) ms.Write(data);
        return new FirmwareImage
        {
            Data = ms.ToArray(), Kind = kind, FormatName = name, BaseAddress = min,
            FormatDetail = $"หลายช่วงแอดเดรสที่อยู่ห่างกัน (เริ่ม 0x{min:X}) นำมาต่อกันเพื่อวิเคราะห์",
        };
    }
}

internal static class IntelHex
{
    public static FirmwareImage? TryParse(string text)
    {
        var lines = text.Split('\n', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
        if (lines.Length < 2 || !lines[0].StartsWith(':')) return null;
        var records = new List<(long, byte[])>();
        long upper = 0;
        foreach (var line in lines)
        {
            if (!line.StartsWith(':') || line.Length < 11) return null;
            byte[] rec;
            try { rec = Convert.FromHexString(line.AsSpan(1)); }
            catch (FormatException) { return null; }
            var count = rec[0];
            if (rec.Length != count + 5) return null;
            var addr = (rec[1] << 8) | rec[2];
            switch (rec[3])
            {
                case 0x00: records.Add((upper + addr, rec[4..(4 + count)])); break;
                case 0x01: goto done;
                case 0x02: upper = ((rec[4] << 8) | rec[5]) << 4; break;
                case 0x04: upper = (long)((rec[4] << 8) | rec[5]) << 16; break;
            }
        }
    done:
        return records.Count == 0 ? null : FirmwareImage.FromRecords(records, ImageKind.IntelHex, "Intel HEX");
    }
}

internal static class SRecord
{
    public static FirmwareImage? TryParse(string text)
    {
        var lines = text.Split('\n', StringSplitOptions.RemoveEmptyEntries | StringSplitOptions.TrimEntries);
        if (lines.Length < 2 || !lines.Any(l => l.Length > 2 && l[0] == 'S' && l[1] is '1' or '2' or '3')) return null;
        var records = new List<(long, byte[])>();
        foreach (var line in lines)
        {
            if (line.Length < 4 || line[0] != 'S') return null;
            var type = line[1];
            byte[] rec;
            try { rec = Convert.FromHexString(line.AsSpan(2)); }
            catch (FormatException) { return null; }
            var addrLen = type switch { '1' => 2, '2' => 3, '3' => 4, _ => 0 };
            if (addrLen == 0) continue;
            if (rec.Length < addrLen + 2 || rec[0] != rec.Length - 1) return null;
            long addr = 0;
            for (var i = 0; i < addrLen; i++) addr = (addr << 8) | rec[1 + i];
            records.Add((addr, rec[(1 + addrLen)..^1]));
        }
        return records.Count == 0 ? null : FirmwareImage.FromRecords(records, ImageKind.MotorolaSRecord, "Motorola S-record");
    }
}

internal static class Elf
{
    private static readonly Dictionary<int, (string? Arch, string Name)> Machines = new()
    {
        [2] = ("sparc", "SPARC"), [3] = ("x86", "Intel 80386"), [4] = ("m68k", "Motorola 68000"), [8] = ("mips", "MIPS"),
        [20] = ("ppc", "PowerPC"), [21] = ("ppc", "PowerPC64"), [40] = ("arm", "ARM"), [42] = ("superh", "SuperH"),
        [44] = ("tricore", "Infineon TriCore"), [46] = ("h8", "Renesas H8/300"), [47] = ("h8", "Renesas H8/300H"),
        [48] = ("h8", "Renesas H8S"), [52] = ("m68k", "Motorola ColdFire"), [53] = ("hc12", "Motorola 68HC12"),
        [62] = ("x86", "AMD x86-64"), [70] = ("hc11", "Motorola 68HC11"), [71] = ("hc08", "Motorola 68HC08"),
        [83] = ("avr", "Atmel AVR"), [87] = ("v850", "NEC/Renesas V850 / RH850"), [88] = ("m32r", "Renesas M32R"),
        [105] = ("msp430", "TI MSP430"), [117] = ("m16c", "Renesas M16C"), [120] = ("m32c", "Renesas M32C"),
        [165] = ("i8051", "Intel 8051"), [173] = ("rx", "Renesas RX"), [183] = ("aarch64", "ARM AArch64"),
        [197] = ("rl78", "Renesas RL78"), [243] = ("riscv", "RISC-V"), [0x9026] = ("v850", "V850 (GNU old)"),
    };

    public static FirmwareImage Parse(byte[] raw)
    {
        var is64 = raw[4] == 2;
        var big = raw[5] == 2;
        ushort U16(int o) => big ? BinaryPrimitives.ReadUInt16BigEndian(raw.AsSpan(o)) : BinaryPrimitives.ReadUInt16LittleEndian(raw.AsSpan(o));
        uint U32(int o) => big ? BinaryPrimitives.ReadUInt32BigEndian(raw.AsSpan(o)) : BinaryPrimitives.ReadUInt32LittleEndian(raw.AsSpan(o));
        ulong U64(int o) => big ? BinaryPrimitives.ReadUInt64BigEndian(raw.AsSpan(o)) : BinaryPrimitives.ReadUInt64LittleEndian(raw.AsSpan(o));

        var machine = U16(18);
        Machines.TryGetValue(machine, out var m);
        var archId = m.Arch switch
        {
            "arm" => big ? "arm-be" : "arm-le",
            "ppc" => big ? "ppc-be" : "ppc-le",
            "superh" => big ? "superh-be" : "superh-le",
            "mips" => big ? "mips-be" : "mips-le",
            "sparc" => null,
            var other => other,
        };
        var machineName = m.Name ?? $"e_machine {machine}";

        // Executable sections only: data sections would dilute the statistics.
        var code = new MemoryStream();
        long? baseAddr = null;
        try
        {
            var shoff = is64 ? (long)U64(0x28) : U32(0x20);
            var shentsize = U16(is64 ? 0x3A : 0x2E);
            var shnum = U16(is64 ? 0x3C : 0x30);
            for (var i = 0; i < shnum; i++)
            {
                var sh = (int)(shoff + (long)i * shentsize);
                if (sh + shentsize > raw.Length) break;
                var type = U32(sh + 4);
                var flags = is64 ? U64(sh + 8) : U32(sh + 8);
                var addr = is64 ? (long)U64(sh + 0x10) : U32(sh + 0x0C);
                var off = is64 ? (long)U64(sh + 0x18) : U32(sh + 0x10);
                var size = is64 ? (long)U64(sh + 0x20) : U32(sh + 0x14);
                if (type == 1 && (flags & 0x4) != 0 && off + size <= raw.Length && size > 0)
                {
                    baseAddr ??= addr;
                    code.Write(raw, (int)off, (int)size);
                }
            }
        }
        catch (ArgumentOutOfRangeException)
        {
            // Truncated/odd header: fall back to scanning the whole file.
        }

        var data = code.Length > 0 ? code.ToArray() : raw;
        return new FirmwareImage
        {
            Data = data, Kind = ImageKind.Elf, FormatName = $"ELF {(is64 ? "64" : "32")}-bit {(big ? "big" : "little")} endian",
            FormatDetail = $"ไฟล์ ELF ระบุ CPU เป็น {machineName} (e_machine {machine.ToString(CultureInfo.InvariantCulture)})",
            DeclaredArchId = archId, DeclaredMachine = machineName, BaseAddress = baseAddr,
        };
    }
}

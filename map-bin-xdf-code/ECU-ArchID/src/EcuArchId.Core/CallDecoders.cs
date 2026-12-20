using System.Buffers.Binary;

namespace EcuArchId;

/// <summary>
/// Decodes the target of one call instruction form. Relative targets are file offsets;
/// absolute targets are CPU addresses (the load address is unknown, so only their reuse is measured).
/// </summary>
public sealed class CallDecoder
{
    public required string Id { get; init; }
    public required string Name { get; init; }
    public required BytePattern Pattern { get; init; }
    public required int Align { get; init; }
    public required bool Relative { get; init; }

    /// <summary>Width of an absolute target in bits (unused for relative calls).</summary>
    public int Bits { get; init; } = 16;

    /// <summary>Extracts the target from the bytes at <c>pos</c> (opcode already matched, or arbitrary for the baseline).</summary>
    public required Func<byte[], int, long> Target { get; init; }
}

public static class CallDecoders
{
    private static int Sext(long value, int bits) => (int)((value << (64 - bits)) >> (64 - bits));
    private static ushort Le16(byte[] d, int p) => BinaryPrimitives.ReadUInt16LittleEndian(d.AsSpan(p));
    private static ushort Be16(byte[] d, int p) => BinaryPrimitives.ReadUInt16BigEndian(d.AsSpan(p));
    private static uint Le32(byte[] d, int p) => BinaryPrimitives.ReadUInt32LittleEndian(d.AsSpan(p));
    private static uint Be32(byte[] d, int p) => BinaryPrimitives.ReadUInt32BigEndian(d.AsSpan(p));

    private static CallDecoder Rel(string id, string name, string pattern, int align, Func<byte[], int, long> target) =>
        new() { Id = id, Name = name, Pattern = BytePattern.Parse(pattern), Align = align, Relative = true, Target = target };

    private static CallDecoder Abs(string id, string name, string pattern, int align, int bits, Func<byte[], int, long> target) =>
        new() { Id = id, Name = name, Pattern = BytePattern.Parse(pattern), Align = align, Relative = false, Bits = bits, Target = target };

    public static readonly IReadOnlyDictionary<string, CallDecoder> All = new[]
    {
        Rel("ppc-bl", "bl", "[48/FC]????[01/03]", 4, (d, p) => p + Sext(Be32(d, p) & 0x03FFFFFC, 26)),
        Rel("vle-e-bl", "e_bl", "[78/FE]????[01/01]", 2, (d, p) => p + Sext(Be32(d, p) & 0x01FFFFFE, 25)),
        Rel("arm-bl-le", "bl", "??????EB", 4, (d, p) => p + 8 + ((long)Sext(Le32(d, p) & 0xFFFFFF, 24) << 2)),
        Rel("arm-bl-be", "bl", "EB??????", 4, (d, p) => p + 8 + ((long)Sext(Be32(d, p) & 0xFFFFFF, 24) << 2)),
        Rel("thumb-bl", "bl", "??[F0/F8]??[D0/D0]", 2, (d, p) =>
        {
            int h1 = Le16(d, p), h2 = Le16(d, p + 2);
            var s = (h1 >> 10) & 1;
            var i1 = ~(((h2 >> 13) & 1) ^ s) & 1;
            var i2 = ~(((h2 >> 11) & 1) ^ s) & 1;
            var imm = (s << 24) | (i1 << 23) | (i2 << 22) | ((h1 & 0x3FF) << 12) | ((h2 & 0x7FF) << 1);
            return p + 4 + Sext(imm, 25);
        }),
        Rel("aarch64-bl", "bl", "??????[94/FC]", 4, (d, p) => p + ((long)Sext(Le32(d, p) & 0x3FFFFFF, 26) << 2)),
        Rel("v850-jarl22", "jarl disp22,lp", "[80/C0]FF[00/01]??", 2, (d, p) =>
            p + Sext(((Le16(d, p) & 0x3F) << 16) | Le16(d, p + 2), 22)),
        Rel("v850-jarl32", "jarl disp32,lp", "FF02[00/01]??????", 2, (d, p) => p + (int)Le32(d, p + 2)),
        Rel("tricore-call", "call", "6D??????", 2, (d, p) =>
        {
            var w = Le32(d, p);
            var disp = ((w >> 16) & 0xFFFF) | (((w >> 8) & 0xFF) << 16);
            return p + 2L * Sext(disp, 24);
        }),
        Abs("c166-calls", "calls seg,addr", "DA??????", 2, 24, (d, p) => ((long)d[p + 1] << 16) | Le16(d, p + 2)),
        Abs("c166-calla", "calla cc_UC,addr", "CA00????", 2, 16, (d, p) => Le16(d, p + 2)),
        Abs("m16c-jsra", "jsr.a abs20", "FD????[00/F0]", 1, 20, (d, p) => d[p + 1] | (d[p + 2] << 8) | ((d[p + 3] & 0x0F) << 16)),
        Rel("m16c-jsrw", "jsr.w rel16", "F5????", 1, (d, p) => p + 1 + (short)Le16(d, p + 1)),
        Abs("m32c-jsra", "jsr.a abs24", "CD??????", 1, 24, (d, p) => d[p + 1] | (d[p + 2] << 8) | (d[p + 3] << 16)),
        Abs("m68k-jsr-abs", "jsr abs.l", "4EB9????????", 2, 32, (d, p) => Be32(d, p + 2)),
        Rel("m68k-bsrw", "bsr.w", "6100????", 2, (d, p) => p + 2 + (short)Be16(d, p + 2)),
        Abs("hc12-jsr", "jsr ext", "16????", 1, 16, (d, p) => Be16(d, p + 1)),
        Abs("hc11-jsr", "jsr ext", "BD????", 1, 16, (d, p) => Be16(d, p + 1)),
        Abs("hc08-jsr", "jsr ext", "CD????", 1, 16, (d, p) => Be16(d, p + 1)),
        Abs("i8051-lcall", "lcall", "12????", 1, 16, (d, p) => Be16(d, p + 1)),
        Rel("mcs96-lcall", "lcall", "EF????", 1, (d, p) => p + 3 + (short)Le16(d, p + 1)),
        Abs("h8-jsr24", "jsr @abs24", "5E??????", 2, 24, (d, p) => (d[p + 1] << 16) | (d[p + 2] << 8) | d[p + 3]),
        Rel("rx-bsrw", "bsr.w", "39????", 1, (d, p) => p + (short)Le16(d, p + 1)),
        Abs("rl78-call", "call !addr16", "FD????", 1, 16, (d, p) => Le16(d, p + 1)),
        Abs("k78k0-call", "call !addr16", "9A????", 1, 16, (d, p) => Le16(d, p + 1)),
        Rel("m32r-bl24", "bl disp24", "FE??????", 2, (d, p) =>
            (p & ~3) + ((long)Sext((d[p + 1] << 16) | (d[p + 2] << 8) | d[p + 3], 24) << 2)),
        Abs("avr-call", "call", "[0E/0E][94/FE]????", 2, 22, (d, p) =>
        {
            int h1 = Le16(d, p), h2 = Le16(d, p + 2);
            return 2L * ((((h1 >> 4) & 0x1F) << 17) | ((h1 & 1) << 16) | h2);
        }),
        Abs("msp430-call", "call #abs", "B012????", 2, 16, (d, p) => Le16(d, p + 2)),
        Abs("z80-call", "call nn", "CD????", 1, 16, (d, p) => Le16(d, p + 1)),
        Abs("m6502-jsr", "jsr abs", "20????", 1, 16, (d, p) => Le16(d, p + 1)),
    }.ToDictionary(c => c.Id);
}

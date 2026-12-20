namespace EcuArchId;

/// <summary>
/// Offsets where a function of one CPU can begin: right after one of its return instructions
/// (skipping erased fill and a delay slot) or at one of its prologue patterns.
/// </summary>
public sealed class FunctionStarts
{
    private const int Slack = 8;    // delay slot or alignment padding after a return
    private const int MaxFill = 64; // 0x00/0xFF padding between functions

    private readonly bool[] _start;

    private FunctionStarts(bool[] start, int count)
    {
        _start = start;
        Count = count;
    }

    public int Count { get; }

    public bool IsStart(long offset) => offset >= 0 && offset < _start.Length && _start[offset];

    public static FunctionStarts Build(ArchDef arch, byte[] data, ByteStats stats)
    {
        var len = data.Length;
        var returnEnds = new bool[len + 1];
        var any = false;
        foreach (var p in arch.Patterns.Where(p => p.Role == "return"))
        {
            p.Pattern.ForEachMatch(data, pos =>
            {
                if (!stats.IsActive(pos)) return;
                returnEnds[pos + p.Pattern.Length] = true;
                any = true;
            });
        }

        var start = new bool[len];
        var count = 0;
        if (any)
        {
            var cum = new int[len + 2];
            for (var i = 0; i <= len; i++) cum[i + 1] = cum[i] + (returnEnds[i] ? 1 : 0);
            var fill = 0;
            for (var o = 1; o < len; o++)
            {
                fill = data[o - 1] is 0x00 or 0xFF ? fill + 1 : 0;
                var q = o - Math.Min(fill, MaxFill);
                var lo = Math.Max(0, q - Slack);
                if (cum[o + 1] - cum[lo] > 0 && stats.IsActive(o))
                {
                    start[o] = true;
                    count++;
                }
            }
        }

        foreach (var p in arch.Patterns.Where(p => p.Role == "prologue" && p.Pattern.FixedBits >= 16))
        {
            p.Pattern.ForEachMatch(data, pos =>
            {
                if (!start[pos] && stats.IsActive(pos))
                {
                    start[pos] = true;
                    count++;
                }
            });
        }
        return new FunctionStarts(start, count);
    }
}

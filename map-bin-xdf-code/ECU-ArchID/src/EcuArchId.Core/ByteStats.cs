namespace EcuArchId;

public enum BlockKind : byte { Erased, Code, Data, Random }

/// <summary>
/// Splits the image into 256-byte blocks: erased flash (0xFF/0x00 fill) is ignored, everything else is
/// scanned. Also provides the byte frequencies used as the "random data" baseline.
/// </summary>
public sealed class ByteStats
{
    public const int BlockSize = 256;

    public ByteStats(ReadOnlySpan<byte> data)
    {
        Length = data.Length;
        var blocks = (data.Length + BlockSize - 1) / BlockSize;
        Blocks = new BlockKind[blocks];
        var counts = new long[256];
        var blockCounts = new int[256];

        for (var b = 0; b < blocks; b++)
        {
            var start = b * BlockSize;
            var block = data.Slice(start, Math.Min(BlockSize, data.Length - start));
            Array.Clear(blockCounts);
            foreach (var x in block) blockCounts[x]++;
            var max = blockCounts.Max();
            if (max >= block.Length * 0.97 || block.Length < 16)
            {
                Blocks[b] = BlockKind.Erased;
                continue;
            }
            Blocks[b] = BlockKind.Code; // refined by the entropy pass below
            ActiveBytes += block.Length;
            for (var i = 0; i < 256; i++) counts[i] += blockCounts[i];
        }

        ByteFrequency = new double[256];
        if (ActiveBytes > 0)
            for (var i = 0; i < 256; i++) ByteFrequency[i] = (counts[i] + 0.5) / (ActiveBytes + 128.0);

        // Entropy over 4 KB windows to tell code/data from compressed or encrypted areas.
        const int window = 4096;
        var windowCounts = new int[256];
        for (var w = 0; w * window < data.Length; w++)
        {
            var start = w * window;
            var slice = data.Slice(start, Math.Min(window, data.Length - start));
            Array.Clear(windowCounts);
            foreach (var x in slice) windowCounts[x]++;
            var h = Entropy(windowCounts, slice.Length);
            for (var b = start / BlockSize; b < Math.Min(Blocks.Length, (start + slice.Length) / BlockSize + 1); b++)
            {
                if (Blocks[b] == BlockKind.Erased) continue;
                Blocks[b] = h >= 7.6 ? BlockKind.Random : h >= 4.0 ? BlockKind.Code : BlockKind.Data;
            }
        }

        var all = new int[256];
        foreach (var x in data) all[x]++;
        Entropy8 = Entropy(all, data.Length);
        ErasedFraction = data.Length == 0 ? 1 : 1.0 - (double)ActiveBytes / data.Length;
        RandomFraction = ActiveBytes == 0 ? 0 : Blocks.Count(k => k == BlockKind.Random) * (double)BlockSize / ActiveBytes;
    }

    public int Length { get; }
    public BlockKind[] Blocks { get; }
    public long ActiveBytes { get; }
    public double[] ByteFrequency { get; }
    public double Entropy8 { get; }
    public double ErasedFraction { get; }
    public double RandomFraction { get; }

    public bool IsActive(int offset) => offset >= 0 && offset < Length && Blocks[offset / BlockSize] != BlockKind.Erased;

    private static double Entropy(int[] counts, int n)
    {
        if (n == 0) return 0;
        double h = 0;
        foreach (var c in counts)
        {
            if (c == 0) continue;
            var p = (double)c / n;
            h -= p * Math.Log2(p);
        }
        return h;
    }
}

public static class Stat
{
    /// <summary>
    /// −log10 P(X ≥ k) for X ~ Poisson(λ): how surprising k hits are if the bytes were not this CPU's code.
    /// </summary>
    public static double PoissonSurprise(long k, double lambda)
    {
        if (k <= 0) return 0;
        lambda = Math.Max(lambda, 1e-9);
        if (k <= lambda) return 0;
        // log pmf(k) + log(1 + λ/(k+1) + λ²/((k+1)(k+2)) + …)
        var logPmf = k * Math.Log(lambda) - lambda - LogGamma(k + 1.0);
        double sum = 1, term = 1;
        for (var j = 1; j < 2000; j++)
        {
            term *= lambda / (k + j);
            sum += term;
            if (term < 1e-12 * sum) break;
        }
        var logTail = logPmf + Math.Log(sum);
        return Math.Max(0, -logTail / Math.Log(10));
    }

    /// <summary>Lanczos approximation of ln Γ(x), accurate to ~1e-13 for x &gt; 0.</summary>
    public static double LogGamma(double x)
    {
        ReadOnlySpan<double> g =
        [
            0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313,
            -176.61502916214059, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7,
        ];
        if (x < 0.5) return Math.Log(Math.PI / Math.Abs(Math.Sin(Math.PI * x))) - LogGamma(1 - x);
        x -= 1;
        var a = g[0];
        var t = x + 7.5;
        for (var i = 1; i < 9; i++) a += g[i] / (x + i);
        return 0.5 * Math.Log(2 * Math.PI) + (x + 0.5) * Math.Log(t) - t + Math.Log(a);
    }
}

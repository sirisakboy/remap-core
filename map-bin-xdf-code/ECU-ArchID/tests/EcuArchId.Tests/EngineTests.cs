using System.Buffers.Binary;
using System.Text;
using Xunit;

namespace EcuArchId.Tests;

public class SignatureDatabaseTests
{
    [Fact]
    public void BuiltInDatabaseLoadsAndEveryExampleMatchesItsPattern()
    {
        // SignatureDb.Load throws if any example does not match its own pattern.
        var db = SignatureDb.BuiltIn;
        Assert.True(db.Architectures.Count >= 30);
        foreach (var arch in db.Architectures)
        foreach (var p in arch.Patterns.Concat(arch.Markers))
        {
            Assert.True(p.Pattern.MatchAt(p.ExampleBytes, 0), $"{arch.Id}/{p.Name}");
            Assert.False(string.IsNullOrWhiteSpace(p.Expect), $"{arch.Id}/{p.Name} has no disassembler expectation");
        }
    }

    [Fact]
    public void EveryArchitectureNamesHowItWasVerified()
    {
        foreach (var arch in SignatureDb.BuiltIn.Architectures)
        {
            Assert.NotNull(arch.Verify);
            Assert.Contains(arch.Verify!.Tool, new[] { "ghidra", "ida" });
        }
    }

    [Fact]
    public void CalibrationIsEmbedded()
    {
        var withRates = SignatureDb.BuiltIn.Architectures.SelectMany(a => a.Patterns).Count(p => p.ForeignRate > 0);
        Assert.True(withRates > 50, "calibration.json should give most patterns a measured foreign rate");
    }
}

public class BytePatternTests
{
    [Theory]
    [InlineData("4E800020", "4E800020", true)]
    [InlineData("4E800020", "4E800021", false)]
    [InlineData("9421[80/80]??", "9421FFF0", true)]
    [InlineData("9421[80/80]??", "94210010", false)]
    [InlineData("ECF?", "ECF4", true)]
    [InlineData("ECF?", "ECE4", false)]
    [InlineData("?? [40/40] 2D E9", "00482DE9", true)]
    public void Matches(string pattern, string hex, bool expected) =>
        Assert.Equal(expected, BytePattern.Parse(pattern).MatchAt(BytePattern.ParseHex(hex), 0));

    [Fact]
    public void FindsEveryOccurrence()
    {
        var p = BytePattern.Parse("000B0009");
        var data = BytePattern.ParseHex("11000B000922000B0009");
        var hits = new List<int>();
        p.ForEachMatch(data, hits.Add);
        Assert.Equal([1, 6], hits);
    }

    [Fact]
    public void RejectsValueOutsideMask() => Assert.Throws<FormatException>(() => BytePattern.Parse("[08/07]"));

    [Fact]
    public void CountsFixedBits() => Assert.Equal(12, BytePattern.Parse("4F2?").FixedBits);
}

public class StatisticsTests
{
    [Fact]
    public void PoissonSurpriseMatchesHandCalculation()
    {
        // P(X >= 10 | λ = 1) ≈ 1.11e-7, so −log10 ≈ 6.95.
        Assert.InRange(Stat.PoissonSurprise(10, 1), 6.85, 7.05);
        Assert.Equal(0, Stat.PoissonSurprise(3, 5));
        Assert.True(Stat.PoissonSurprise(1000, 10) > Stat.PoissonSurprise(100, 10));
    }

    [Fact]
    public void LogGammaIsAccurate()
    {
        Assert.Equal(Math.Log(24), Stat.LogGamma(5), 10);
        Assert.Equal(Math.Log(3628800), Stat.LogGamma(11), 9);
    }
}

public class ContainerTests
{
    [Fact]
    public void IntelHexWithExtendedLinearAddress()
    {
        var hex = ":020000040800F2\n:04000000AABBCCDDEE\n:00000001FF\n";
        var img = FirmwareImage.FromBytes(Encoding.ASCII.GetBytes(hex));
        Assert.Equal(ImageKind.IntelHex, img.Kind);
        Assert.Equal(0x08000000, img.BaseAddress);
        Assert.Equal(new byte[] { 0xAA, 0xBB, 0xCC, 0xDD }, img.Data);
    }

    [Fact]
    public void MotorolaSRecord()
    {
        var srec = "S00600004844521B\nS3090000100011223344F6\nS70500000000FA\n";
        var img = FirmwareImage.FromBytes(Encoding.ASCII.GetBytes(srec));
        Assert.Equal(ImageKind.MotorolaSRecord, img.Kind);
        Assert.Equal(0x1000, img.BaseAddress);
        Assert.Equal(new byte[] { 0x11, 0x22, 0x33, 0x44 }, img.Data);
    }

    [Fact]
    public void ElfHeaderNamesTheCpu()
    {
        var elf = new byte[0x200];
        elf[0] = 0x7F; elf[1] = (byte)'E'; elf[2] = (byte)'L'; elf[3] = (byte)'F';
        elf[4] = 1; elf[5] = 2; // 32-bit, big endian
        BinaryPrimitives.WriteUInt16BigEndian(elf.AsSpan(18), 42); // EM_SH
        var img = FirmwareImage.FromBytes(elf);
        Assert.Equal(ImageKind.Elf, img.Kind);
        Assert.Equal("superh-be", img.DeclaredArchId);
    }

    [Fact]
    public void WinOlsProjectIsNotFirmware()
    {
        var kp = new byte[64];
        Encoding.ASCII.GetBytes("WinOLS File").CopyTo(kp, 4);
        var r = new Analyzer().Analyze(kp, "map.kp");
        Assert.Equal(ImageKind.WinOlsProject, r.Image.Kind);
        Assert.Null(r.Best);
    }
}

public class DetectionTests
{
    private static readonly Analyzer Analyzer = new();

    [Theory]
    [InlineData(1)]
    [InlineData(2)]
    [InlineData(3)]
    public void RandomBytesAreNotReportedAsAnyCpu(int seed)
    {
        var data = new byte[256 * 1024];
        new Random(seed).NextBytes(data);
        var r = Analyzer.Analyze(data, "random.bin");
        Assert.True(r.Best == null || r.Best.Confidence < 50, $"random data reported as {r.Best?.Arch.Id} {r.Best?.Confidence}%");
    }

    [Fact]
    public void ErasedFlashIsReportedAsEmpty()
    {
        var data = Enumerable.Repeat((byte)0xFF, 128 * 1024).ToArray();
        var r = Analyzer.Analyze(data, "erased.bin");
        Assert.Null(r.Best);
        Assert.NotEmpty(r.Notes);
    }

    /// <summary>Random bytes with compiler-style functions of one CPU sprinkled in (built from verified encodings).</summary>
    private static byte[] Synthetic(string[] functionHex, int align, int seed)
    {
        var rng = new Random(seed);
        var data = new byte[192 * 1024];
        rng.NextBytes(data);
        var bodies = functionHex.Select(BytePattern.ParseHex).ToArray();
        for (var off = 0; off < data.Length - 64; off += 96 + rng.Next(0, 64) * align)
        {
            off -= off % align;
            var f = bodies[rng.Next(bodies.Length)];
            f.CopyTo(data, off);
        }
        return data;
    }

    [Fact]
    public void DetectsSuperHBigEndian()
    {
        var data = Synthetic(["2FE64F226EF3", "6EF64F26000B0009", "410B0009"], 2, 7);
        Assert.Equal("superh-be", Analyzer.Analyze(data, "sh.bin").Best?.Arch.Id);
    }

    [Fact]
    public void DetectsPowerPc()
    {
        var data = Synthetic(["9421FFF07C0802A690010014", "800100147C0803A6382100104E800020"], 4, 11);
        Assert.Equal("ppc-be", Analyzer.Analyze(data, "ppc.bin").Best?.Arch.Id);
    }

    [Fact]
    public void DetectsV850()
    {
        var data = Synthetic(["031EF0FF63FF0D00", "23FF0D00031E10007F00", "84070180", "66063F00"], 2, 13);
        Assert.Equal("v850", Analyzer.Analyze(data, "v850.bin").Best?.Arch.Id);
    }
}

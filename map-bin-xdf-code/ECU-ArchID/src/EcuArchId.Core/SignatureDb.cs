using System.Text.Json;
using System.Text.Json.Serialization;

namespace EcuArchId;

public sealed class PatternDef
{
    public string Name { get; set; } = "";
    public string Role { get; set; } = "";
    public string Bytes { get; set; } = "";
    public string? Example { get; set; }
    public double Weight { get; set; } = 1;
    public string? Expect { get; set; }
    public string? Variant { get; set; }
    public string? VerifyTarget { get; set; }

    /// <summary>Highest hit rate (per KB) measured in other CPUs' code; set by tools/ calibration.</summary>
    [JsonIgnore] public double ForeignRate { get; set; }
    [JsonIgnore] public string? ForeignSource { get; set; }

    [JsonIgnore] public BytePattern Pattern { get; internal set; } = null!;

    /// <summary>The concrete bytes used to prove the pattern with a disassembler.</summary>
    [JsonIgnore] public byte[] ExampleBytes => BytePattern.ParseHex(Example ?? Bytes);
}

public sealed class VerifyDef
{
    public string Tool { get; set; } = "";
    public string Target { get; set; } = "";
    public string? Context { get; set; }
}

public sealed class ArchDef
{
    public string Id { get; set; } = "";
    public string Name { get; set; } = "";
    public string Family { get; set; } = "";
    public string Endian { get; set; } = "";
    public int Align { get; set; } = 1;
    public string? Ghidra { get; set; }
    public List<string> GhidraAlt { get; set; } = [];
    public string? Ida { get; set; }
    public string Ecus { get; set; } = "";
    public VerifyDef? Verify { get; set; }
    public List<PatternDef> Patterns { get; set; } = [];
    public List<PatternDef> Markers { get; set; } = [];
    public List<string> Calls { get; set; } = [];
    public List<string> Structures { get; set; } = [];
    public string? VariantRule { get; set; }

    public override string ToString() => Name;
}

public sealed class SignatureDb
{
    public int Version { get; set; }
    public string Syntax { get; set; } = "";
    public List<ArchDef> Architectures { get; set; } = [];

    private static readonly JsonSerializerOptions Options = new()
    {
        PropertyNameCaseInsensitive = true,
        ReadCommentHandling = JsonCommentHandling.Skip,
        AllowTrailingCommas = true,
    };

    private static readonly Lazy<SignatureDb> BuiltInDb = new(() =>
    {
        var asm = typeof(SignatureDb).Assembly;
        using var stream = asm.GetManifestResourceStream("EcuArchId.signatures.json")
            ?? throw new InvalidOperationException("Embedded signature database missing");
        var db = Load(stream);
        using var cal = asm.GetManifestResourceStream("EcuArchId.calibration.json");
        if (cal != null) db.ApplyCalibration(Calibration.Load(cal));
        return db;
    });

    /// <summary>The database compiled into the program.</summary>
    public static SignatureDb BuiltIn => BuiltInDb.Value;

    public ArchDef? Find(string id) => Architectures.FirstOrDefault(a => a.Id == id);

    public static string Key(ArchDef arch, PatternDef p) => arch.Id + "/" + p.Name;

    public void ApplyCalibration(Calibration cal)
    {
        foreach (var arch in Architectures)
            foreach (var p in arch.Patterns.Concat(arch.Markers))
            {
                if (!cal.Foreign.TryGetValue(Key(arch, p), out var entry)) continue;
                p.ForeignRate = entry.Rate;
                p.ForeignSource = entry.Source;
            }
    }

    /// <summary>
    /// Uses signatures.json next to the executable when present (user-extended database),
    /// otherwise the built-in copy.
    /// </summary>
    public static SignatureDb LoadDefault()
    {
        var external = Path.Combine(AppContext.BaseDirectory, "signatures.json");
        if (!File.Exists(external)) return BuiltIn;
        using var fs = File.OpenRead(external);
        return Load(fs);
    }

    public static SignatureDb Load(Stream stream)
    {
        var db = JsonSerializer.Deserialize<SignatureDb>(stream, Options) ?? throw new InvalidDataException("Empty signature database");
        foreach (var arch in db.Architectures)
        {
            if (arch.Align is not (1 or 2 or 4)) throw new InvalidDataException($"{arch.Id}: align must be 1, 2 or 4");
            foreach (var p in arch.Patterns.Concat(arch.Markers))
            {
                try
                {
                    p.Pattern = BytePattern.Parse(p.Bytes);
                }
                catch (FormatException ex)
                {
                    throw new InvalidDataException($"{arch.Id} / {p.Name}: {ex.Message}", ex);
                }
                if (!p.Pattern.MatchAt(p.ExampleBytes, 0))
                    throw new InvalidDataException($"{arch.Id} / {p.Name}: example {p.Example} does not match pattern {p.Bytes}");
            }
            foreach (var call in arch.Calls)
                if (!CallDecoders.All.ContainsKey(call)) throw new InvalidDataException($"{arch.Id}: unknown call decoder '{call}'");
            foreach (var s in arch.Structures)
                if (!StructureChecks.All.ContainsKey(s)) throw new InvalidDataException($"{arch.Id}: unknown structure check '{s}'");
        }
        return db;
    }
}

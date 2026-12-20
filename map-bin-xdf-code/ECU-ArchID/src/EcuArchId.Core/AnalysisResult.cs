namespace EcuArchId;

public enum EvidenceKind { Pattern, CallReuse, Structure, Marker, Container }

/// <summary>One line of proof shown to the user.</summary>
public sealed record EvidenceItem(
    EvidenceKind Kind,
    string Name,
    string Detail,
    long Count,
    double Expected,
    double Surprise,
    double Points);

public sealed class Candidate
{
    public required ArchDef Arch { get; init; }
    public double Evidence { get; set; }
    public int Confidence { get; set; }
    public string? Variant { get; set; }
    public string? VariantReason { get; set; }
    public string? GhidraLanguage { get; set; }
    public string? GhidraNote { get; set; }
    public long? BaseAddress { get; set; }
    public string? BaseAddressReason { get; set; }
    public int Phase { get; set; }

    /// <summary>Sum of the three largest uncapped pattern surprises (tie-breaker between byte orders).</summary>
    public double RawStrength { get; set; }
    public List<EvidenceItem> Items { get; } = [];

    public string DisplayName => Variant == null ? Arch.Name : $"{Arch.Name}  [{Variant}]";
}

public sealed class AnalysisResult
{
    public required string FileName { get; init; }
    public required long FileSize { get; init; }
    public required string Sha256 { get; init; }
    public required FirmwareImage Image { get; init; }
    public required ByteStats Stats { get; init; }
    public required List<Candidate> Candidates { get; init; }
    public List<string> Notes { get; } = [];
    public List<string> Strings { get; init; } = [];
    public TimeSpan Elapsed { get; set; }

    public Candidate? Best => Candidates.Count > 0 && Candidates[0].Confidence > 0 ? Candidates[0] : null;

    /// <summary>One-line verdict for lists and the console.</summary>
    public string Verdict => Best == null
        ? "ไม่พบโค้ด CPU ที่ระบุได้"
        : $"{Best.DisplayName} ({Best.Confidence}%)";
}

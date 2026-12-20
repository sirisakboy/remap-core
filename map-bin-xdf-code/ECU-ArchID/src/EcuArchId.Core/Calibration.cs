using System.Text.Json;

namespace EcuArchId;

/// <summary>
/// Measured background rates: for every pattern, the highest hits-per-KB seen in code of other CPUs.
/// Produced by <c>tools/EcuArchId.Tools calibrate</c> from a public reference corpus.
/// </summary>
public sealed class Calibration
{
    public sealed class Entry
    {
        public double Rate { get; set; }
        public string? Source { get; set; }
        public double OwnRate { get; set; }
    }

    public string Generated { get; set; } = "";
    public string Corpus { get; set; } = "";
    public Dictionary<string, Entry> Foreign { get; set; } = [];

    private static readonly JsonSerializerOptions Options = new() { PropertyNameCaseInsensitive = true, WriteIndented = true };

    public static Calibration Load(Stream s) => JsonSerializer.Deserialize<Calibration>(s, Options) ?? new Calibration();

    public static Calibration Load(string path)
    {
        using var fs = File.OpenRead(path);
        return Load(fs);
    }

    public void Save(string path) => File.WriteAllText(path, JsonSerializer.Serialize(this, Options));
}

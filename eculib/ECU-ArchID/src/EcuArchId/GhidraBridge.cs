using System.Diagnostics;
using System.Globalization;
using System.Text;
using System.Xml.Linq;

namespace EcuArchId.App;

/// <summary>
/// One cross-check result from tools/ghidra/ArchCheck.java: Ghidra follows code flow from 300 seeds in the real
/// bytes and in the same bytes shuffled inside each 4 KB block.
/// </summary>
internal sealed record GhidraCheckRow(string Language, long FlowInstructions, double ErrorsPerK, double ShuffledErrorsPerK)
{
    /// <summary>Enough instructions were followed for the error rate to mean something.</summary>
    public bool Enough => FlowInstructions >= 1000;

    /// <summary>
    /// Higher is better. Dense instruction sets (V850/RH850) decode almost any bytes with few errors, sparse ones
    /// (TriCore, PowerPC) fail on random bytes so often that any structure looks good. The right language decodes the
    /// real bytes with few errors AND far cleaner than shuffled bytes: (shuffled + 1) / (real + 1)^2.
    /// </summary>
    public double Score => Enough ? (ShuffledErrorsPerK + 1) / Math.Pow(ErrorsPerK + 1, 2) : 0;

    /// <summary>A score of 1 or more is a clear verdict.</summary>
    public bool Clear => Score >= 1;

    public static List<GhidraCheckRow> Rank(IEnumerable<GhidraCheckRow> rows) => rows.OrderByDescending(r => r.Score).ToList();
}

/// <summary>Finds a local Ghidra and drives analyzeHeadless (import + open, or decode-quality check).</summary>
internal sealed class GhidraBridge
{
    private HashSet<string>? _languages;

    private GhidraBridge(string dir) => Dir = dir;

    public string Dir { get; }
    public string Version => FileVersion(Dir);

    public static GhidraBridge? Locate(string? preferred = null)
    {
        foreach (var dir in Candidates(preferred))
        {
            try
            {
                if (File.Exists(Path.Combine(dir, "support", "analyzeHeadless.bat")) && File.Exists(Path.Combine(dir, "ghidraRun.bat")))
                    return new GhidraBridge(Path.GetFullPath(dir));
            }
            catch (Exception) { /* bad path */ }
        }
        return null;
    }

    private static IEnumerable<string> Candidates(string? preferred)
    {
        if (!string.IsNullOrWhiteSpace(preferred)) yield return preferred;
        var env = Environment.GetEnvironmentVariable("GHIDRA_INSTALL_DIR");
        if (!string.IsNullOrWhiteSpace(env)) yield return env;
        var lastrun = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "ghidra", "lastrun");
        if (File.Exists(lastrun)) yield return File.ReadAllText(lastrun).Trim();
        foreach (var root in new[] { @"C:\Reverse Engineering Tools", @"C:\Tools", @"C:\", @"D:\", Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles),
                     Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), "Downloads") })
        {
            if (!Directory.Exists(root)) continue;
            IEnumerable<string> level1;
            try { level1 = Directory.EnumerateDirectories(root, "ghidra*").ToList(); }
            catch (Exception) { continue; }
            foreach (var d in level1.OrderByDescending(d => d, StringComparer.OrdinalIgnoreCase))
            {
                yield return d;
                IEnumerable<string> level2;
                try { level2 = Directory.EnumerateDirectories(d, "ghidra*").ToList(); }
                catch (Exception) { continue; }
                foreach (var d2 in level2) yield return d2;
            }
        }
    }

    private static string FileVersion(string dir)
    {
        var props = Path.Combine(dir, "Ghidra", "application.properties");
        if (!File.Exists(props)) return "?";
        var line = File.ReadLines(props).FirstOrDefault(l => l.StartsWith("application.version=", StringComparison.Ordinal));
        return line?.Split('=', 2)[1].Trim() ?? "?";
    }

    /// <summary>Language IDs this installation (including installed extensions) can load.</summary>
    public bool HasLanguage(string id)
    {
        if (_languages == null)
        {
            _languages = new HashSet<string>(StringComparer.Ordinal);
            var roots = new List<string> { Path.Combine(Dir, "Ghidra") };
            var user = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "ghidra", $"ghidra_{Version}_PUBLIC", "Extensions");
            if (Directory.Exists(user)) roots.Add(user);
            foreach (var root in roots)
            {
                IEnumerable<string> files;
                try { files = Directory.EnumerateFiles(root, "*.ldefs", SearchOption.AllDirectories).ToList(); }
                catch (Exception) { continue; }
                foreach (var f in files)
                {
                    try
                    {
                        foreach (var l in XDocument.Load(f).Descendants("language"))
                            if (l.Attribute("id")?.Value is { } v) _languages.Add(v);
                    }
                    catch (Exception) { /* malformed ldefs */ }
                }
            }
        }
        return _languages.Contains(id);
    }

    private string? JavaHome()
    {
        var props = Path.Combine(Dir, "support", "launch.properties");
        if (File.Exists(props))
        {
            var line = File.ReadLines(props).FirstOrDefault(l => l.StartsWith("JAVA_HOME_OVERRIDE=", StringComparison.Ordinal));
            var v = line?.Split('=', 2)[1].Trim();
            if (!string.IsNullOrEmpty(v) && Directory.Exists(v)) return v;
        }
        var env = Environment.GetEnvironmentVariable("JAVA_HOME");
        return !string.IsNullOrEmpty(env) && Directory.Exists(env) ? env : null;
    }

    private static List<string> ImportArgs(string file, string language, long? baseAddress, FirmwareImage image)
    {
        var args = new List<string> { "-import", file, "-processor", language };
        if (image.Kind == ImageKind.RawBinary)
        {
            args.AddRange(["-loader", "BinaryLoader"]);
            if (baseAddress is { } b) args.AddRange(["-loader-baseAddr", "0x" + b.ToString("X", CultureInfo.InvariantCulture)]);
        }
        return args;
    }

    private async Task<(int Exit, string Output)> RunHeadless(IEnumerable<string> args, Action<string>? progress, CancellationToken ct)
    {
        var bat = Path.Combine(Dir, "support", "analyzeHeadless.bat");
        var all = new[] { bat }.Concat(args).ToList();
        if (all.Any(a => a.Contains('"'))) throw new InvalidOperationException("พาธมีเครื่องหมาย \" ใช้กับ Ghidra ไม่ได้");
        var psi = new ProcessStartInfo(Path.Combine(Environment.SystemDirectory, "cmd.exe"))
        {
            Arguments = "/d /s /c \"" + string.Join(" ", all.Select(a => "\"" + a + "\"")) + "\"",
            UseShellExecute = false,
            CreateNoWindow = true,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            RedirectStandardInput = true,
            StandardOutputEncoding = Encoding.UTF8,
            StandardErrorEncoding = Encoding.UTF8,
        };
        if (JavaHome() is { } jh)
        {
            psi.Environment["JAVA_HOME"] = jh;
            psi.Environment["PATH"] = Path.Combine(jh, "bin") + ";" + Environment.GetEnvironmentVariable("PATH");
        }
        var output = new StringBuilder();
        using var p = new Process { StartInfo = psi };
        p.OutputDataReceived += (_, e) => { if (e.Data == null) return; lock (output) output.AppendLine(e.Data); if (e.Data.Contains("INFO  ", StringComparison.Ordinal)) progress?.Invoke(e.Data); };
        p.ErrorDataReceived += (_, e) => { if (e.Data != null) lock (output) output.AppendLine(e.Data); };
        p.Start();
        p.StandardInput.Close();
        p.BeginOutputReadLine();
        p.BeginErrorReadLine();
        try
        {
            await p.WaitForExitAsync(ct);
        }
        catch (OperationCanceledException)
        {
            try { p.Kill(true); } catch (Exception) { /* exited */ }
            throw;
        }
        lock (output) return (p.ExitCode, output.ToString());
    }

    /// <summary>Imports the file into a Ghidra project with the chosen language/base, then opens Ghidra on it.</summary>
    public async Task<string> ImportAndOpenAsync(string file, FirmwareImage image, string language, long? baseAddress, Action<string>? progress, CancellationToken ct)
    {
        var projects = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), "ECU-ArchID Projects");
        Directory.CreateDirectory(projects);
        var name = new string(Path.GetFileNameWithoutExtension(file).Select(ch => char.IsLetterOrDigit(ch) || ch is '-' or '_' ? ch : '_').ToArray());
        if (name.Length > 40) name = name[..40];
        var lang = language.Split(':')[0].Replace('/', '_');
        var project = $"{name}_{lang}";
        var args = new List<string> { projects, project };
        args.AddRange(ImportArgs(file, language, baseAddress, image));
        args.AddRange(["-noanalysis", "-overwrite"]);
        var (exit, output) = await RunHeadless(args, progress, ct);
        if (exit != 0 || !output.Contains("Import succeeded", StringComparison.Ordinal))
            throw new InvalidOperationException("Ghidra import ไม่สำเร็จ:\n" + Tail(output));
        var gpr = Path.Combine(projects, project + ".gpr");
        Process.Start(new ProcessStartInfo(Path.Combine(Dir, "ghidraRun.bat"), "\"" + gpr + "\"")
        {
            UseShellExecute = true,
            WorkingDirectory = Dir,
            WindowStyle = ProcessWindowStyle.Minimized,
        });
        return gpr;
    }

    /// <summary>
    /// Runs ArchCheck.java once per language on the image bytes and on a shuffled copy, and returns Ghidra's
    /// decode-quality numbers. Only copies in a temporary folder are imported; the original file is only read.
    /// </summary>
    public async Task<List<GhidraCheckRow>> CrossCheckAsync(FirmwareImage image, IEnumerable<(string Language, long? Base)> languages,
        Action<string>? progress, CancellationToken ct)
    {
        var scripts = Path.Combine(AppContext.BaseDirectory, "ghidra_scripts");
        var work = Path.Combine(Path.GetTempPath(), "ECU-ArchID-check-" + Guid.NewGuid().ToString("N")[..8]);
        var input = Path.Combine(work, "in");
        Directory.CreateDirectory(input);
        File.WriteAllBytes(Path.Combine(input, "real.bin"), image.Data);
        File.WriteAllBytes(Path.Combine(input, "shuf.bin"), Shuffle(image.Data));
        var csv = Path.Combine(work, "check.csv");
        var rows = new List<GhidraCheckRow>();
        try
        {
            var i = 0;
            foreach (var (language, baseAddress) in languages)
            {
                ct.ThrowIfCancellationRequested();
                progress?.Invoke($"Ghidra กำลังถอดโค้ดด้วยภาษา {language} ...");
                var args = new List<string> { work, "check" + i++, "-import", input, "-processor", language, "-loader", "BinaryLoader" };
                if ((baseAddress ?? image.BaseAddress) is { } b) args.AddRange(["-loader-baseAddr", "0x" + b.ToString("X", CultureInfo.InvariantCulture)]);
                args.AddRange(["-noanalysis", "-scriptPath", scripts, "-postScript", "ArchCheck.java", csv, "-deleteProject"]);
                var (_, output) = await RunHeadless(args, null, ct);
                var lines = File.Exists(csv) ? File.ReadAllLines(csv).Where(l => l.Contains("," + language + ",", StringComparison.Ordinal)).ToList() : [];
                var real = lines.LastOrDefault(l => l.StartsWith("\"real.bin\"", StringComparison.Ordinal));
                var shuf = lines.LastOrDefault(l => l.StartsWith("\"shuf.bin\"", StringComparison.Ordinal));
                if (real == null || shuf == null)
                {
                    progress?.Invoke($"ภาษา {language}: Ghidra ไม่ได้ผลลัพธ์ ({Tail(output, 2)})");
                    continue;
                }
                rows.Add(new GhidraCheckRow(language, (long)Column(real, 3), Column(real, 1), Column(shuf, 1)));
            }
        }
        finally
        {
            try { Directory.Delete(work, true); } catch (Exception) { /* Ghidra may still hold a lock briefly */ }
        }
        return rows;
    }

    // CSV: file,language,seeds,linear_valid,linear_mean_run,linear_invalid_rate,flow_instructions,flow_errors,errors_per_k
    // fromEnd 1 = errors_per_k, 3 = flow_instructions.
    private static double Column(string line, int fromEnd)
    {
        var parts = line.Split(',');
        return double.Parse(parts[^fromEnd], CultureInfo.InvariantCulture);
    }

    /// <summary>Same bytes in random order inside each 4 KB block; erased blocks stay as they are.</summary>
    internal static byte[] Shuffle(byte[] data)
    {
        var copy = (byte[])data.Clone();
        var rnd = new Random(12345);
        for (var b = 0; b < copy.Length; b += 4096)
        {
            var block = copy.AsSpan(b, Math.Min(4096, copy.Length - b));
            int ff = 0, zero = 0;
            foreach (var x in block) { if (x == 0xFF) ff++; else if (x == 0) zero++; }
            if (ff >= block.Length * 0.97 || zero >= block.Length * 0.97) continue;
            rnd.Shuffle(block);
        }
        return copy;
    }

    private static string Tail(string text, int lines = 12) =>
        string.Join("\n", text.Split('\n').Select(l => l.TrimEnd()).Where(l => l.Length > 0).TakeLast(lines));
}

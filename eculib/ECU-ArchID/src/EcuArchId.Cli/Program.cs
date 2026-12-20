using System.Globalization;
using System.Text;
using System.Text.Json;
using EcuArchId;

Console.OutputEncoding = Encoding.UTF8;

var json = false;
var verbose = false;
var top = 3;
string? csvPath = null;
string? explainArch = null;
var inputs = new List<string>();
for (var i = 0; i < args.Length; i++)
{
    switch (args[i].ToLowerInvariant())
    {
        case "-json": json = true; break;
        case "-v": verbose = true; break;
        case "-top" when i + 1 < args.Length: top = int.Parse(args[++i], CultureInfo.InvariantCulture); break;
        case "-csv" when i + 1 < args.Length: csvPath = args[++i]; break;
        case "-list" when i + 1 < args.Length:
            inputs.AddRange(File.ReadAllLines(args[++i]).Select(l => l.Trim()).Where(l => l.Length > 0));
            break;
        case "-arch" when i + 1 < args.Length: explainArch = args[++i]; break;
        case "-h" or "-help" or "/?":
            PrintUsage();
            return 0;
        default: inputs.Add(args[i]); break;
    }
}
if (inputs.Count == 0)
{
    PrintUsage();
    return 1;
}

var files = new List<string>();
foreach (var input in inputs)
{
    if (Directory.Exists(input)) files.AddRange(Directory.EnumerateFiles(input, "*", SearchOption.AllDirectories).Order(StringComparer.OrdinalIgnoreCase));
    else if (File.Exists(input)) files.Add(input);
    else Console.Error.WriteLine($"ไม่พบ: {input}");
}

var analyzer = new Analyzer();
var csv = csvPath != null ? new StreamWriter(csvPath, false, new UTF8Encoding(true)) : null;
csv?.WriteLine("file,size,format,cpu_id,cpu,variant,confidence,ghidra_language,base_address,second_cpu,second_confidence,sha256");

foreach (var file in files)
{
    AnalysisResult r;
    try
    {
        r = analyzer.AnalyzeFile(file);
    }
    catch (Exception ex) when (ex is IOException or UnauthorizedAccessException)
    {
        Console.Error.WriteLine($"{file}: อ่านไม่ได้ ({ex.Message})");
        continue;
    }

    var best = r.Best;
    var second = r.Candidates.Skip(1).FirstOrDefault(c => c.Confidence > 0);
    csv?.WriteLine(string.Join(",", Csv(file), r.FileSize, Csv(r.Image.FormatName), best?.Arch.Id ?? "", Csv(best?.Arch.Name ?? ""),
        Csv(best?.Variant ?? ""), best?.Confidence ?? 0, best?.GhidraLanguage ?? "", best?.BaseAddress is { } b ? $"0x{b:X}" : "",
        second?.Arch.Id ?? "", second?.Confidence ?? 0, r.Sha256));

    if (json)
    {
        Console.WriteLine(JsonSerializer.Serialize(new
        {
            file,
            size = r.FileSize,
            sha256 = r.Sha256,
            format = r.Image.FormatName,
            best = best == null ? null : new
            {
                id = best.Arch.Id, name = best.Arch.Name, variant = best.Variant, confidence = best.Confidence,
                ghidra = best.GhidraLanguage, ida = best.Arch.Ida, baseAddress = best.BaseAddress, evidence = Math.Round(best.Evidence, 2),
            },
            candidates = r.Candidates.Take(top).Select(c => new { id = c.Arch.Id, confidence = c.Confidence, evidence = Math.Round(c.Evidence, 2) }),
            notes = r.Notes,
        }));
        continue;
    }

    Console.WriteLine($"{file}");
    Console.WriteLine($"  {r.FileSize / 1024.0:N0} KB  {r.Image.FormatName}  ว่าง {r.Stats.ErasedFraction:P0}  ({r.Elapsed.TotalMilliseconds:0} ms)");
    if (best == null)
    {
        Console.WriteLine("  CPU: ไม่พบโค้ด CPU ที่ระบุได้");
    }
    else
    {
        Console.WriteLine($"  CPU: {best.DisplayName}   {best.Confidence}%");
        Console.WriteLine($"     Ghidra: {best.GhidraLanguage ?? "(ไม่มี)"}   IDA: {best.Arch.Ida}{(best.BaseAddress is { } ba ? $"   Base: 0x{ba:X}" : "")}");
        if (best.VariantReason != null) Console.WriteLine($"     {best.VariantReason}");
        foreach (var c in r.Candidates.Skip(1).Take(top - 1).Where(c => c.Confidence > 0))
            Console.WriteLine($"     อันดับรอง: {c.Arch.Name} {c.Confidence}%");
    }
    foreach (var n in r.Notes) Console.WriteLine($"  ! {n}");
    if (explainArch != null && r.Candidates.FirstOrDefault(c => c.Arch.Id == explainArch) is { } shown)
    {
        Console.WriteLine($"     หลักฐานของ {shown.Arch.Id}: evidence={shown.Evidence:0.00} conf={shown.Confidence}%");
        foreach (var e in shown.Items.OrderByDescending(e => e.Points).Take(8))
            Console.WriteLine($"       [{e.Kind}] {e.Name}: {e.Detail}  n={e.Count} คาด={e.Expected:0.##} surprise={e.Surprise:0.#} pts={e.Points:0.#}");
    }
    if (verbose && r.Candidates.Count > 0)
    {
        foreach (var e in r.Candidates[0].Items.OrderByDescending(e => e.Surprise))
            Console.WriteLine($"     [{e.Kind}] {e.Name}: {e.Detail}  n={e.Count} คาด={e.Expected:0.##} surprise={e.Surprise:0.#}");
        foreach (var c in r.Candidates.Take(top))
            Console.WriteLine($"     {c.Arch.Id,-10} evidence={c.Evidence,7:0.00} conf={c.Confidence,3}%");
    }
}
csv?.Dispose();
return 0;

static string Csv(string s) => s.Contains(',') || s.Contains('"') ? "\"" + s.Replace("\"", "\"\"") + "\"" : s;

static void PrintUsage()
{
    Console.WriteLine("ECU ArchID: ตรวจว่าไฟล์เฟิร์มแวร์ (.bin/.hex/.s19/.elf) เป็นของ CPU ตระกูลไหน");
    Console.WriteLine();
    Console.WriteLine("ใช้งาน: ecuarchid [ตัวเลือก] <ไฟล์หรือโฟลเดอร์> ...");
    Console.WriteLine("  -v          แสดงหลักฐานทั้งหมด");
    Console.WriteLine("  -top N      แสดง N อันดับ (ค่าเริ่มต้น 3)");
    Console.WriteLine("  -json       ผลแบบ JSON บรรทัดละไฟล์");
    Console.WriteLine("  -csv FILE   บันทึกผลทุกไฟล์เป็น CSV");
    Console.WriteLine("  -list FILE  อ่านรายชื่อไฟล์จากไฟล์ข้อความ (บรรทัดละไฟล์)");
    Console.WriteLine("  -arch ID    แสดงหลักฐานของ CPU ที่ระบุ (เช่น -arch v850)");
}

<#
.SYNOPSIS
  Lets Ghidra itself judge which language decodes each firmware file best, to check ECU ArchID's answers.

.DESCRIPTION
  Every file is imported as a raw binary once per language (base 0) and ArchCheck.java measures:
    flow_instructions     instructions Ghidra's real disassembler recovers following control flow from 300 seeds
    errors_per_k          disassembly errors / conflicts per 1000 instructions
  The same is done on a copy of every file whose bytes are shuffled inside each 4 KB block (erased blocks stay).

    score = (errors per 1000 on the shuffled copy + 1) / (errors per 1000 on the real file + 1)^2

  Dense instruction sets (V850/RH850 above all) decode almost any bytes with few errors, and sparse ones (TriCore,
  PowerPC) fail on random bytes so often that any structure looks good. The right language decodes the real bytes
  with few errors AND far cleaner than shuffled bytes. Ghidra's verdict is the language with the highest score among
  those that followed at least 1000 instructions, if that score is 1 or more (the same rule as the ECU ArchID window).
  Raw rows go to -Out (CSV), the ranked summary to the same name with .md. Original files are only read.

.EXAMPLE
  .\run-crosscheck.ps1 -GhidraDir "C:\ghidra_12.1.2_PUBLIC" -FileList files.txt -Out ghidra-check.csv
#>
param(
    [Parameter(Mandatory)] [string]$GhidraDir,
    [Parameter(Mandatory)] [string]$FileList,
    [Parameter(Mandatory)] [string]$Out,
    [string[]]$Languages = @(
        "SuperH:BE:32:SH-2A", "V850:LE:32:default", "RH850:LE:32:default", "M16C/60:LE:16:default", "M16C/80:LE:16:default",
        "PowerPC:BE:32:default", "PowerPC:BE:64:VLE-32addr", "tricore:LE:32:tc29x", "ARM:LE:32:Cortex",
        "HCS-12X:BE:24:default", "8051:BE:16:default"),
    [string]$JavaHome = $env:JAVA_HOME
)
$ErrorActionPreference = "Stop"
$scripts = $PSScriptRoot
$work = Join-Path ([IO.Path]::GetTempPath()) ("ecu-archid-crosscheck-" + [Guid]::NewGuid().ToString("N").Substring(0, 8))
$import = Join-Path $work "files"
New-Item -ItemType Directory -Force $import | Out-Null

if (-not $JavaHome) {
    $override = Get-Content (Join-Path $GhidraDir "support\launch.properties") | Where-Object { $_ -like "JAVA_HOME_OVERRIDE=*" } | Select-Object -First 1
    if ($override) { $JavaHome = ($override -split "=", 2)[1].Trim() }
}
if ($JavaHome) { $env:JAVA_HOME = $JavaHome; $env:PATH = (Join-Path $JavaHome "bin") + ";" + $env:PATH }

function Write-Shuffled([string]$src, [string]$dst) {
    $data = [IO.File]::ReadAllBytes($src)
    $rnd = New-Object Random 12345
    for ($b = 0; $b -lt $data.Length; $b += 4096) {
        $n = [Math]::Min(4096, $data.Length - $b)
        $ff = 0; $zero = 0
        for ($i = $b; $i -lt $b + $n; $i++) { if ($data[$i] -eq 0xFF) { $ff++ } elseif ($data[$i] -eq 0) { $zero++ } }
        if ($ff -ge $n * 0.97 -or $zero -ge $n * 0.97) { continue }
        for ($i = $n - 1; $i -gt 0; $i -= 1) {
            $j = $rnd.Next($i + 1)
            $t = $data[$b + $i]; $data[$b + $i] = $data[$b + $j]; $data[$b + $j] = $t
        }
    }
    [IO.File]::WriteAllBytes($dst, $data)
}

# Copies with short ASCII names (Ghidra project names must be simple); the map ties them back.
$map = @()
$k = 0
foreach ($f in Get-Content $FileList -Encoding UTF8 | Where-Object { $_.Trim() }) {
    $id = "f{0:D3}" -f $k++
    Copy-Item -LiteralPath $f -Destination (Join-Path $import "$id.bin")
    Write-Shuffled (Join-Path $import "$id.bin") (Join-Path $import "$id-shuf.bin")
    $map += [pscustomobject]@{ id = $id; file = $f }
}
$map | Export-Csv -NoTypeInformation -Encoding UTF8 ([IO.Path]::ChangeExtension($Out, ".map.csv"))

$headless = Join-Path $GhidraDir "support\analyzeHeadless.bat"
$n = 0
foreach ($lang in $Languages) {
    $n++
    Write-Host "[$n/$($Languages.Count)] $lang"
    $proj = Join-Path $work "proj"
    New-Item -ItemType Directory -Force $proj | Out-Null
    $cmd = '/d /s /c ""' + $headless + '" "' + $proj + '" check -import "' + $import + '" -processor ' + $lang +
           ' -loader BinaryLoader -noanalysis -scriptPath "' + $scripts + '" -postScript ArchCheck.java "' + $Out + '" -deleteProject"'
    $proc = Start-Process -FilePath "$env:SystemRoot\System32\cmd.exe" -ArgumentList $cmd -NoNewWindow -Wait -PassThru `
        -RedirectStandardOutput (Join-Path $work "log-$n.txt") -RedirectStandardError (Join-Path $work "err-$n.txt")
    if ($proc.ExitCode -ne 0) { Write-Warning "$lang exit $($proc.ExitCode) (see $work)" }
}

# Summary: rank languages by score.
$rows = Get-Content $Out -Encoding UTF8 | ForEach-Object {
    $c = $_.Split(",")
    [pscustomobject]@{ copy = $c[0].Trim('"') -replace "\.bin$", ""; lang = $c[1]; flow = [long]$c[6]; perK = [double]$c[8] }
}
$md = @("# Cross-check with Ghidra", "",
    "Ghidra decoded each file in every listed language, and the same file with its bytes shuffled inside each 4 KB block.",
    "Score = (errors per 1000 on shuffled bytes + 1) / (errors per 1000 on the real file + 1)^2. The highest score, if 1 or more, is Ghidra's verdict.", "")
foreach ($m in $map) {
    $md += "## $([IO.Path]::GetFileName($m.file))", "", "| Ghidra language | Instructions | Errors/1000 | Errors/1000 shuffled | Score |", "|:-|:-|:-|:-|:-|"
    $ranked = foreach ($r in $rows | Where-Object copy -eq $m.id) {
        $s = $rows | Where-Object { $_.copy -eq "$($m.id)-shuf" -and $_.lang -eq $r.lang } | Select-Object -Last 1
        if (-not $s) { continue }
        [pscustomobject]@{ lang = $r.lang; flow = $r.flow; real = $r.perK; shuf = $s.perK; lift = if ($r.flow -ge 1000) { ($s.perK + 1) / [Math]::Pow($r.perK + 1, 2) } else { 0 } }
    }
    foreach ($r in $ranked | Sort-Object lift -Descending) {
        $md += "| {0} | {1:N0} | {2:0.0} | {3:0.0} | **{4:0.00}** |" -f $r.lang, $r.flow, $r.real, $r.shuf, $r.lift
    }
    $md += ""
}
$summary = [IO.Path]::ChangeExtension($Out, ".md")
[IO.File]::WriteAllLines($summary, [string[]]$md, (New-Object Text.UTF8Encoding($false)))
Write-Host "done: $Out, summary $summary"

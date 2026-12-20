<#
.SYNOPSIS
  Lets IDA judge which processor module decodes each firmware file best (for CPUs that Ghidra lacks, such as H8 and RL78).

.DESCRIPTION
  Every file is loaded as a raw binary once per IDA processor, and ida_archcheck.py follows code flow from up to
  300 evenly spaced seeds and counts decode problems per 1000 instructions. The same is done on a copy of the file
  whose bytes are shuffled inside every 4 KB block (erased blocks stay as they are).

    score = (errors per 1000 on the shuffled copy + 1) / (errors per 1000 on the real file + 1)^2

  Dense instruction sets decode almost anything and sparse ones fail on random bytes, so neither number alone proves
  much. The right processor decodes the real bytes with few errors AND far cleaner than shuffled bytes. The highest score, if 1 or more, is IDA's
  verdict. All work happens on copies in a temporary folder; the original files are only read.

.EXAMPLE
  .\run-crosscheck.ps1 -FileList files.txt -Out ida-check.md
#>
param(
    [Parameter(Mandatory)] [string]$FileList,
    [Parameter(Mandatory)] [string]$Out,
    [string]$Idat = "C:\Program Files\IDA Professional 9.3\idat.exe",
    [string[]]$Processors = @("h8s300", "rl78", "m16c60", "m32c80", "rh850", "v850e1", "sh3b", "8051", "78k0", "arm", "fr", "hcs12", "6811")
)
$ErrorActionPreference = "Stop"
$work = Join-Path ([IO.Path]::GetTempPath()) ("ecu-archid-ida-check-" + [Guid]::NewGuid().ToString("N").Substring(0, 8))
New-Item -ItemType Directory -Force $work | Out-Null
$script = Join-Path $work "ida_archcheck.py"
Copy-Item (Join-Path $PSScriptRoot "ida_archcheck.py") $script -Force
$csv = Join-Path $work "check.csv"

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

$files = @()
$k = 0
foreach ($f in Get-Content $FileList -Encoding UTF8 | Where-Object { $_.Trim() }) {
    $id = "f{0:D3}" -f $k++
    Copy-Item -LiteralPath $f -Destination (Join-Path $work "$id.bin")
    Write-Shuffled (Join-Path $work "$id.bin") (Join-Path $work "$id-shuf.bin")
    $files += [pscustomobject]@{ id = $id; file = $f }
}

foreach ($f in $files) {
    foreach ($copy in @($f.id, "$($f.id)-shuf")) {
        foreach ($proc in $Processors) {
            Get-ChildItem $work -Filter "$copy.*" | Where-Object { $_.Extension -ne ".bin" } | Remove-Item -ErrorAction SilentlyContinue
            $p = Start-Process -FilePath $Idat -Wait -PassThru -NoNewWindow -RedirectStandardOutput (Join-Path $work "stdout.txt") -ArgumentList @(
                "-A", "-c", "-p$proc", "-L`"$work\$copy-$proc.log`"", "-S`"`"$script`" `"$csv`" $proc`"", "`"$work\$copy.bin`"")
            if ($p.ExitCode -ne 0) { Write-Warning "$copy $proc exit $($p.ExitCode)" }
        }
    }
    Write-Host "done: $($f.file)"
}

$rows = Get-Content $csv | ForEach-Object {
    $c = $_.Split(",")
    [pscustomobject]@{ copy = $c[0].Trim('"') -replace "\.bin$", ""; proc = $c[1]; instructions = [int]$c[3]; perK = [double]$c[5] }
}
$md = @("# Cross-check with IDA", "", "IDA decoded each file with every listed processor module and the same file with its bytes shuffled.",
    "Score = (errors per 1000 on shuffled bytes + 1) / (errors per 1000 on the real file + 1)^2. The highest score, if 1 or more, is IDA's verdict.", "")
foreach ($f in $files) {
    $real = $rows | Where-Object copy -eq $f.id
    $shuf = $rows | Where-Object copy -eq "$($f.id)-shuf"
    $ranked = foreach ($r in $real) {
        $s = $shuf | Where-Object proc -eq $r.proc | Select-Object -First 1
        if (-not $s) { continue }
        [pscustomobject]@{ proc = $r.proc; ins = $r.instructions; real = $r.perK; shuf = $s.perK; lift = ($s.perK + 1) / [Math]::Pow($r.perK + 1, 2) }
    }
    $ranked = $ranked | Sort-Object lift -Descending
    $md += "## $([IO.Path]::GetFileName($f.file))", "", "| IDA processor | Instructions | Errors/1000 | Errors/1000 shuffled | Score |", "|:-|:-|:-|:-|:-|"
    foreach ($r in $ranked) {
        $md += "| {0} | {1:N0} | {2:0.0} | {3:0.0} | **{4:0.00}** |" -f $r.proc, $r.ins, $r.real, $r.shuf, $r.lift
    }
    $md += ""
}
[IO.File]::WriteAllLines($Out, [string[]]$md, (New-Object Text.UTF8Encoding($false)))
Write-Host "wrote $Out (work folder: $work)"

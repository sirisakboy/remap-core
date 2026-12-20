<#
.SYNOPSIS
  Proves the IDA-verified part of the signature database with IDA's own processor modules (batch mode).

.EXAMPLE
  .\verify-signatures.ps1 -Idat "C:\Program Files\IDA Professional 9.3\idat.exe"
#>
param(
    [string]$Idat = "C:\Program Files\IDA Professional 9.3\idat.exe",
    [string]$Signatures = (Join-Path $PSScriptRoot "..\..\src\EcuArchId.Core\Signatures\signatures.json"),
    [string]$Out = (Join-Path $PSScriptRoot "..\..\docs\verify-ida.md")
)
$ErrorActionPreference = "Stop"
$db = Get-Content $Signatures -Raw -Encoding UTF8 | ConvertFrom-Json
$work = Join-Path ([IO.Path]::GetTempPath()) ("ecu-archid-ida-" + [Guid]::NewGuid().ToString("N").Substring(0, 8))
New-Item -ItemType Directory -Force $work | Out-Null
$rows = Join-Path $work "rows.md"
New-Item -ItemType File -Force $rows | Out-Null

foreach ($arch in $db.architectures | Where-Object { $_.verify.tool -eq "ida" }) {
    $proc = $arch.verify.target
    $cases = @()
    foreach ($p in @($arch.patterns) + @($arch.markers) | Where-Object { $_ }) {
        $hex = if ($p.example) { $p.example } else { $p.bytes }
        $cases += "$($arch.id)`t$($hex -replace '\s', '')`t$($p.expect)"
    }
    $tsv = Join-Path $work "$($arch.id).tsv"
    [IO.File]::WriteAllLines($tsv, [string[]]$cases)
    $bin = Join-Path $work "$($arch.id).bin"
    $bytes = New-Object byte[] (16 * $cases.Count + 16)
    for ($i = 0; $i -lt $cases.Count; $i++) {
        $hex = $cases[$i].Split("`t")[1]
        for ($j = 0; $j -lt $hex.Length / 2; $j++) { $bytes[16 * $i + $j] = [Convert]::ToByte($hex.Substring(2 * $j, 2), 16) }
    }
    [IO.File]::WriteAllBytes($bin, $bytes)
    # IDA splits the -S argument at spaces, so run the helper from the temp folder.
    $script = Join-Path $work "ida_decode.py"
    Copy-Item (Join-Path $PSScriptRoot "ida_decode.py") $script -Force
    $p = Start-Process -FilePath $Idat -Wait -PassThru -NoNewWindow -ArgumentList @("-A", "-c", "-p$proc", "-L`"$work\$($arch.id).log`"", "-S`"`"$script`" `"$tsv`" `"$rows`"`"", "`"$bin`"")
    Write-Host "$($arch.id) ($proc): exit $($p.ExitCode)"
}

$lines = Get-Content $rows -Encoding UTF8
$ok = ($lines | Where-Object { $_ -like "| OK*" }).Count
$fail = ($lines | Where-Object { $_ -like "| FAIL*" }).Count
$header = @("# Signature check with IDA", "", "IDA decoded every example byte string of the architectures that Ghidra does not support.", "",
    "**$ok OK, $fail FAIL**", "", "| Result | Arch | Bytes | IDA processor | Expected | IDA says |", "|:-|:-|:-|:-|:-|:-|")
[IO.File]::WriteAllLines($Out, [string[]]($header + $lines), (New-Object Text.UTF8Encoding($false)))
Write-Host "wrote $Out ($ok OK, $fail FAIL)"

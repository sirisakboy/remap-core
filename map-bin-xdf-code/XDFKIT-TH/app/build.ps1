# Builds build\bin\XDFKIT-TH.exe for 64-bit Windows.
#   powershell -File build.ps1
# Needs Go, Node.js and the Wails CLI (go install github.com/wailsapp/wails/v2/cmd/wails@latest).

Set-Location -LiteralPath $PSScriptRoot

# App and engine use the repository's locked release version.
$versionFile = Join-Path $PSScriptRoot '..\..\..\VERSION'
$editionFile = Join-Path $PSScriptRoot '..\..\..\EDITION'
$releaseVersion = (Get-Content -Raw -LiteralPath $versionFile).Trim()
$releaseEdition = (Get-Content -Raw -LiteralPath $editionFile).Trim()
if ($releaseVersion -notmatch '^4\.5\.\d{3}$') { throw "Invalid remap-core VERSION: $releaseVersion" }
if ($releaseEdition -notmatch '^\d{4}-\d{2}$') { throw "Invalid remap-core EDITION: $releaseEdition" }

$wails = Join-Path (go env GOPATH) 'bin\wails.exe'
if (-not (Test-Path -LiteralPath $wails)) { $wails = 'wails' }

& $wails build -platform windows/amd64 -ldflags "-X go.nyet.org/xdfkit/api.Version=$releaseVersion -X go.nyet.org/xdfkit/api.Edition=$releaseEdition -X xdfkit-th.AppVersion=$releaseVersion -X xdfkit-th.AppEdition=$releaseEdition"
exit $LASTEXITCODE

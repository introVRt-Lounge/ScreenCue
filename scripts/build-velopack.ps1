#Requires -Version 5.1
<#
.SYNOPSIS
  PyInstaller --onedir + Velopack pack (single Setup.exe install/update path).
#>
param(
    [string]$Version = "",
    [string]$PackId = "ScreenCue",
    [string]$VpkVersion = "1.2.161",
    [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path,
    [string]$ReleaseNotesPath = "",
    [string]$IconPath = "",
    [switch]$SkipToolInstall,
    [switch]$SkipPyInstaller
)

$ErrorActionPreference = "Stop"

if (-not $Version) {
    $Version = (& (Join-Path $RepoRoot ".venv\Scripts\python.exe") -c "from screencue.app_version import APP_VERSION; print(APP_VERSION)").Trim()
    if (-not $Version) { throw "Could not resolve APP_VERSION" }
}

$publishDir = Join-Path $RepoRoot "artifacts\publish"
$rawDir = Join-Path $RepoRoot "artifacts\publish-raw\ScreenCue"
$velopackOut = Join-Path $RepoRoot "artifacts\velopack"
$python = Join-Path $RepoRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    $python = (Get-Command py -ErrorAction Stop).Source
    $pythonArgs = @("-3.12")
} else {
    $pythonArgs = @()
}

Write-Host "Building ScreenCue $Version (Velopack-only release path)"

if (-not $SkipPyInstaller) {
    & $python @pythonArgs (Join-Path $RepoRoot "tools\build_beta.py")
    if ($LASTEXITCODE -ne 0) { throw "tools/build_beta.py failed ($LASTEXITCODE)" }
}

if (-not (Test-Path (Join-Path $rawDir "ScreenCue.exe"))) {
    throw "PyInstaller output missing: $rawDir\ScreenCue.exe"
}

if (Test-Path $publishDir) { Remove-Item $publishDir -Recurse -Force }
New-Item -ItemType Directory -Force -Path $publishDir, $velopackOut | Out-Null
Copy-Item -Path (Join-Path $rawDir "*") -Destination $publishDir -Recurse -Force

if (-not $SkipToolInstall) {
    Write-Host "Ensuring vpk $VpkVersion"
    dotnet tool update -g vpk --version $VpkVersion
    if ($LASTEXITCODE -ne 0) {
        dotnet tool install -g vpk --version $VpkVersion
        if ($LASTEXITCODE -ne 0) { throw "vpk tool install failed ($LASTEXITCODE)" }
    }
}

if (-not $IconPath) {
    $IconPath = Join-Path $RepoRoot "packaging\ScreenCue.ico"
}
if (-not (Test-Path $IconPath)) {
    Write-Host "Generating ScreenCue.ico"
    & $python @pythonArgs (Join-Path $RepoRoot "packaging\make_icon.py")
    if ($LASTEXITCODE -ne 0) { throw "make_icon.py failed ($LASTEXITCODE)" }
}
if (-not (Test-Path $IconPath)) {
    throw "Missing icon: $IconPath"
}

Write-Host "Velopack pack $PackId $Version (icon=$IconPath)"
$packArgs = @(
    "pack",
    "--packId", $PackId,
    "--packVersion", $Version,
    "--packDir", $publishDir,
    "--mainExe", "ScreenCue.exe",
    "--packTitle", "ScreenCue",
    "--packAuthors", "introVRt Lounge",
    "--runtime", "win-x64",
    "--noPortable",
    "--icon", $IconPath,
    "--outputDir", $velopackOut
)
if ($ReleaseNotesPath -and (Test-Path $ReleaseNotesPath)) {
    $packArgs += @("--releaseNotes", $ReleaseNotesPath)
}
& vpk @packArgs

if ($LASTEXITCODE -ne 0) { throw "vpk pack failed ($LASTEXITCODE)" }

Get-ChildItem $velopackOut | ForEach-Object {
    Write-Host "Built $($_.FullName) ($([math]::Round($_.Length/1MB,1)) MB)"
}

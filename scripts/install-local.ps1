#Requires -Version 5.1
<#
.SYNOPSIS
  Silently apply the newest ScreenCue Velopack package on this machine (Teemo).

.DESCRIPTION
  Stops ScreenCue, copies artifacts/velopack/*-full.nupkg into the local packages
  dir, runs Update.exe apply --silent, and relaunches. No Setup dialogs - the
  operator should never have to click through an installer.

  Prefer this over launching ScreenCue-win-Setup.exe interactively.
#>
param(
    [string]$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path,
    [string]$InstallRoot = (Join-Path $env:LOCALAPPDATA "ScreenCue"),
    [switch]$NoLaunch
)

$ErrorActionPreference = "Stop"

$velopackDir = Join-Path $RepoRoot "artifacts\velopack"
$nupkg = Get-ChildItem -Path $velopackDir -Filter "ScreenCue-*-full.nupkg" |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1
if (-not $nupkg) {
    throw "No ScreenCue-*-full.nupkg under $velopackDir - run scripts/build-velopack.ps1 first."
}

$updateExe = Join-Path $InstallRoot "Update.exe"
$packagesDir = Join-Path $InstallRoot "packages"
$currentExe = Join-Path $InstallRoot "current\ScreenCue.exe"

Write-Host "Silent apply $($nupkg.Name) -> $InstallRoot"

Get-Process ScreenCue -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 1

if (-not (Test-Path $updateExe)) {
    # Fresh machine: silent Setup, then exit (Setup launches the app unless --silent).
    $setup = Join-Path $velopackDir "ScreenCue-win-Setup.exe"
    if (-not (Test-Path $setup)) {
        throw "Neither Update.exe nor Setup.exe available. Build Velopack first."
    }
    Write-Host "No existing install - running Setup.exe --silent"
    $proc = Start-Process -FilePath $setup -ArgumentList @("--silent") -PassThru -Wait
    if ($proc.ExitCode -notin 0, $null) {
        Write-Host "Setup exit code $($proc.ExitCode) (Velopack sometimes nonzero after success)"
    }
    if (-not $NoLaunch -and (Test-Path $currentExe)) {
        Start-Process $currentExe
    }
    Write-Host "Done (fresh silent Setup)."
    return
}

New-Item -ItemType Directory -Force -Path $packagesDir | Out-Null
Remove-Item (Join-Path $packagesDir ".velopack_lock") -Force -ErrorAction SilentlyContinue
Copy-Item -Path $nupkg.FullName -Destination (Join-Path $packagesDir $nupkg.Name) -Force

$applyArgs = @(
    "apply",
    "--silent",
    "--package", (Join-Path $packagesDir $nupkg.Name)
)
if ($NoLaunch) {
    $applyArgs += "--norestart"
}

& $updateExe @applyArgs
$applyCode = $LASTEXITCODE
Write-Host "Update.exe apply exit=$applyCode"

if (-not $NoLaunch) {
    Start-Sleep -Seconds 1
    if (-not (Get-Process ScreenCue -ErrorAction SilentlyContinue)) {
        if (Test-Path $currentExe) {
            Start-Process $currentExe
        }
    }
}

Get-Item $currentExe -ErrorAction SilentlyContinue |
    Select-Object FullName, LastWriteTime, Length |
    Format-List

Write-Host "Silent apply complete."

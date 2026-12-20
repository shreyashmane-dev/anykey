# Installs ccuse and the optional local Gemini proxy for the current Windows user.
# Does NOT overwrite your existing settings.json or providers.json if they already exist.
$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$claudeDir = Join-Path $env:USERPROFILE ".claude"
$binDir = Join-Path $env:USERPROFILE ".local\bin"

New-Item -ItemType Directory -Path $claudeDir -Force | Out-Null
New-Item -ItemType Directory -Path $binDir -Force | Out-Null

Copy-Item (Join-Path $repoRoot "ccuse\ccuse.py") (Join-Path $claudeDir "ccuse.py") -Force
Copy-Item (Join-Path $repoRoot "ccuse\ccuse.cmd") (Join-Path $binDir "ccuse.cmd") -Force
Copy-Item (Join-Path $repoRoot "proxy\gemini_proxy.py") (Join-Path $claudeDir "gemini_proxy.py") -Force
Copy-Item (Join-Path $repoRoot "proxy\start-gemini-proxy.ps1") (Join-Path $claudeDir "start-gemini-proxy.ps1") -Force

$providersDest = Join-Path $claudeDir "providers.json"
if (-not (Test-Path $providersDest)) {
    Copy-Item (Join-Path $repoRoot "examples\providers.example.json") $providersDest
    Write-Host "Created starter $providersDest (add your real keys with: ccuse key <provider>)"
} else {
    Write-Host "Kept existing $providersDest"
}

Write-Host ""
Write-Host "Installed ccuse to $binDir\ccuse.cmd"
Write-Host "Make sure $binDir is on your PATH, then run: ccuse list"

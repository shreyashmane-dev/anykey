# Starts the local Anthropic-to-Gemini proxy silently in the background (port 8318).
param([switch]$Wait)

$ErrorActionPreference = "Stop"
$scriptPath = Join-Path $PSScriptRoot "gemini_proxy.py"
$healthUrl = "http://127.0.0.1:8318/health"

try {
    $h = Invoke-RestMethod -Uri $healthUrl -TimeoutSec 1
    if ($h.status -eq "ok") { exit 0 }
} catch {}

# Always pick pythonw.exe from the exact same Python installation as python.exe
# (avoids version-mismatch shims on systems with multiple Python installs).
$pythonExe = (& python -c "import sys; print(sys.executable)" 2>$null).Trim()
if (-not $pythonExe -or -not (Test-Path $pythonExe)) {
    throw "Could not locate python.exe"
}
$pythonw = Join-Path (Split-Path $pythonExe) "pythonw.exe"
if (-not (Test-Path $pythonw)) {
    $pythonw = $pythonExe
}

Start-Process -FilePath $pythonw -ArgumentList "`"$scriptPath`"" -WindowStyle Hidden

if ($Wait) {
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Milliseconds 200
        try {
            $h = Invoke-RestMethod -Uri $healthUrl -TimeoutSec 1
            if ($h.status -eq "ok") { exit 0 }
        } catch {}
    }
    Write-Warning "Gemini proxy did not become healthy within 6 seconds. Check $PSScriptRoot\gemini_proxy.log"
    exit 1
}

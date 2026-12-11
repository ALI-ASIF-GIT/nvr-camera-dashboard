# start.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python)) {
    throw "Project virtual environment not found. Create .venv and install requirements.txt first."
}

# The binary and its config are local-only; neither belongs in Git.
$go2rtcPath = Join-Path $PSScriptRoot "go2rtc.exe"
$go2rtc = $null
if (Test-Path -LiteralPath $go2rtcPath) {
    $go2rtc = Start-Process -FilePath $go2rtcPath -WindowStyle Hidden -PassThru
} else {
    Write-Warning "go2rtc.exe is not present. The dashboard will start without live camera streams."
}

# Loopback is the safe default. Set NVR_BIND_HOST only for a controlled reverse-proxy setup.
$bindHost = if ($env:NVR_BIND_HOST) { $env:NVR_BIND_HOST } else { "127.0.0.1" }

try {
    & $python -m uvicorn app:app --host $bindHost --port 8000
}
finally {
    if ($go2rtc -and -not $go2rtc.HasExited) {
        Stop-Process -Id $go2rtc.Id -Force
    }
}

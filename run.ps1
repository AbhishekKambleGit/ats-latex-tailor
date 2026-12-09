$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
$backend = $null
$frontend = $null
try {
    $python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $python)) {
        if (Get-Command py -ErrorAction SilentlyContinue) {
            & py -3 -m venv .venv
        } else {
            & python -m venv .venv
        }
        if ($LASTEXITCODE -ne 0) { throw 'Could not create .venv. Install Python 3.12 or newer.' }
    }
    & $python -c 'import sys; sys.exit(int(sys.version_info < (3, 12)))'
    if ($LASTEXITCODE -ne 0) { throw 'The virtual environment requires Python 3.12 or newer.' }
    & $python -m ensurepip --upgrade
    if ($LASTEXITCODE -ne 0) { throw 'Could not bootstrap pip.' }
    & $python -m pip install -r backend/requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Backend dependency installation failed.' }
    Push-Location frontend
    try {
        & npm.cmd ci
        if ($LASTEXITCODE -ne 0) { throw 'Frontend dependency installation failed.' }
    } finally { Pop-Location }

    $backend = Start-Process -FilePath $python -WorkingDirectory $PSScriptRoot -ArgumentList '-m uvicorn backend.main:app --host 127.0.0.1 --port 8000' -WindowStyle Hidden -PassThru
    $frontend = Start-Process -FilePath (Get-Command node.exe).Source -WorkingDirectory (Join-Path $PSScriptRoot 'frontend') -ArgumentList 'node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5173 --strictPort' -WindowStyle Hidden -PassThru
    Write-Host 'Starting http://127.0.0.1:5173 (API on port 8000). Press Ctrl+C to stop both services.'
    while (-not ($backend.HasExited -or $frontend.HasExited)) { Start-Sleep -Milliseconds 500 }
    if ($backend.HasExited -and $backend.ExitCode -ne 0) { throw "Backend exited with code $($backend.ExitCode). Check port 8000." }
    if ($frontend.HasExited -and $frontend.ExitCode -ne 0) { throw "Frontend exited with code $($frontend.ExitCode). Check port 5173." }
} finally {
    foreach ($service in @($frontend, $backend)) {
        if ($null -ne $service -and -not $service.HasExited) {
            & taskkill.exe /PID $service.Id /T /F | Out-Null
        }
    }
    Pop-Location
}

param(
    [switch]$FrontendOnly
)

$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

if (-not (Test-Path ".env")) {
    throw ".env is missing. Copy .env.example and configure MYSQL_HOST/PORT/DATABASE."
}

$python = Join-Path $PWD ".venv311-restored\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "Python environment not found at $python"
}

$listener = Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
    Where-Object { $_.LocalPort -eq 33317 }
if (-not $listener) {
    $database = Resolve-Path "artifacts\phase13\recovered-mariadb"
    Start-Process -FilePath "C:\xampp\mysql\bin\mysqld.exe" -ArgumentList `
        "--no-defaults","--basedir=C:\xampp\mysql","--datadir=`"$database`"", `
        "--port=33317","--bind-address=127.0.0.1","--innodb-use-native-aio=0" `
        -WindowStyle Hidden
    Start-Sleep -Seconds 5
}

if (-not $FrontendOnly) {
    Start-Process -FilePath $python -ArgumentList `
        "-m","uvicorn","app.api.main:app","--host","127.0.0.1","--port","8000","--env-file",".env" `
        -WorkingDirectory $PWD -WindowStyle Hidden
}

Start-Process -FilePath "npm.cmd" -ArgumentList "run","dev","--","--host","127.0.0.1" `
    -WorkingDirectory (Join-Path $PWD "frontend") -WindowStyle Hidden

Start-Sleep -Seconds 4
Write-Host "Smart Retail Intelligence started."
Write-Host "Frontend: http://127.0.0.1:5173/"
Write-Host "API:      http://127.0.0.1:8000/docs"

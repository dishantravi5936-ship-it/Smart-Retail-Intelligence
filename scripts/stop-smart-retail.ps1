$ports = @(8000, 5173)
foreach ($port in $ports) {
    $connections = Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue |
        Where-Object { $_.LocalPort -eq $port }
    foreach ($connection in $connections) {
        Stop-Process -Id $connection.OwningProcess -ErrorAction SilentlyContinue
    }
}
Write-Host "FastAPI and Vite stopped."

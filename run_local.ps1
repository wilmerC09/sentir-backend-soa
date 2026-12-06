# Script para iniciar ambos microservicios SOA localmente en Windows
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvPython = Join-Path $root ".venv\Scripts\python.exe"
$pythonCmd = if (Test-Path $venvPython) { "`"$venvPython`"" } else { "py" }

Write-Host "Iniciando servicio-ubicacion en http://localhost:8001 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\servicio-ubicacion'; & $pythonCmd -m uvicorn main:app --reload --host 0.0.0.0 --port 8001"

Start-Sleep -Seconds 2

Write-Host "Iniciando servicio-emergencias en http://localhost:8000 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\servicio-emergencias'; `$env:UBICACION_SERVICE_URL='http://localhost:8001'; & $pythonCmd -m uvicorn main:app --reload --host 0.0.0.0 --port 8000"

Write-Host ""
Write-Host "Swagger UI:" -ForegroundColor Yellow
Write-Host "  - Servicio de Emergencias (API Principal): http://localhost:8000/docs"
Write-Host "  - Servicio de Ubicación y Zonas:           http://localhost:8001/docs"

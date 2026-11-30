# Run only from the root with activated venv. Never truncate the main database.
$ErrorActionPreference = 'Stop'
function Invoke-Checked {
    param([string[]]$Arguments)
    & python @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Falló una validación Python (código $LASTEXITCODE)." }
}
if (!(Test-Path backend/main.py) -or !(Test-Path alembic.ini)) { throw 'Ejecuta desde la raíz del proyecto.' }
$previousTestUrl = $env:TEST_DATABASE_URL
try {
    Remove-Item Env:TEST_DATABASE_URL -ErrorAction SilentlyContinue
    Write-Host '1. Pruebas SQLite temporal' -ForegroundColor Cyan
    Invoke-Checked -Arguments @('-m','unittest','discover','-s','tests','-v')
    Write-Host '2. Pruebas Chromium aisladas' -ForegroundColor Cyan
    Invoke-Checked -Arguments @('scripts/test_frontend_browser.py')
    Write-Host '3. Verificar PostgreSQL principal, solo lectura' -ForegroundColor Cyan
    Invoke-Checked -Arguments @('-c', "from backend.database import engine; from sqlalchemy import text; assert engine.url.get_backend_name() == 'postgresql' and engine.url.database == 'travel_beyond' and engine.url.host in ('localhost','127.0.0.1','::1') and not engine.url.query; c=engine.connect(); assert c.execute(text('SELECT current_database()')).scalar_one() == 'travel_beyond'; c.close(); print('Base principal verificada')")
    Invoke-Checked -Arguments @('-m','alembic','current')
    Invoke-Checked -Arguments @('-m','alembic','check')
    Invoke-Checked -Arguments @('-m','scripts.validate_postgresql')
    Invoke-Checked -Arguments @('-m','scripts.validate_finances')
    Write-Host '4. Pruebas PostgreSQL exclusivo de pruebas' -ForegroundColor Cyan
    $testUrl = & python -c "from backend.database import engine; u=engine.url; assert u.get_backend_name() == 'postgresql' and u.database == 'travel_beyond' and u.host in ('localhost','127.0.0.1','::1') and not u.query; print(u.set(database='travel_beyond_test').render_as_string(hide_password=False))"
    if ($LASTEXITCODE -ne 0 -or -not $testUrl -or @($testUrl).Count -ne 1) { throw 'No se pudo configurar PostgreSQL de pruebas.' }
    $env:TEST_DATABASE_URL = $testUrl
    Invoke-Checked -Arguments @('-m','unittest','discover','-s','tests','-v')
    Write-Host 'VALIDACIONES AUTOMATIZADAS COMPLETADAS. Falta validación manual y revisión del respaldo.' -ForegroundColor Green
} finally {
    if ($null -eq $previousTestUrl) { Remove-Item Env:TEST_DATABASE_URL -ErrorAction SilentlyContinue }
    else { $env:TEST_DATABASE_URL = $previousTestUrl }
    Remove-Variable testUrl, previousTestUrl -ErrorAction SilentlyContinue
}

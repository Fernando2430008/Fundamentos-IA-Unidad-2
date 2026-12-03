$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

$candidates = @(
    (Join-Path $PSScriptRoot '.venv\Scripts\python.exe'),
    (Join-Path $PSScriptRoot '..\.venv\Scripts\python.exe'),
    (Join-Path $PSScriptRoot '..\..\graph-explorer\.venv\Scripts\python.exe')
)

$pythonExe = $null
foreach ($cand in $candidates) {
    if (Test-Path -LiteralPath $cand) {
        & $cand -c 'import PySide6, openpyxl, reportlab, PIL' *> $null
        if ($LASTEXITCODE -eq 0) {
            $pythonExe = $cand
            break
        }
    }
}

if (-not $pythonExe) {
    $pythonExe = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $pythonExe)) {
        python -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el entorno. Instala Python 3.11 o posterior.' }
    }
    & $pythonExe -m pip --version *> $null
    if ($LASTEXITCODE -ne 0) { & $pythonExe -m ensurepip --upgrade }
    & $pythonExe -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'No se pudieron instalar las dependencias.' }
}

& $pythonExe main.py @args
if ($LASTEXITCODE -ne 0) { throw "La aplicacion finalizo con codigo $LASTEXITCODE." }

@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

set "PY_EXE="
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "import PySide6" >nul 2>nul
    if not errorlevel 1 set "PY_EXE=%~dp0.venv\Scripts\python.exe"
)
if not defined PY_EXE if exist "..\.venv\Scripts\python.exe" (
    "..\.venv\Scripts\python.exe" -c "import PySide6" >nul 2>nul
    if not errorlevel 1 set "PY_EXE=%~dp0..\.venv\Scripts\python.exe"
)
if not defined PY_EXE if exist "..\..\graph-explorer\.venv\Scripts\python.exe" (
    "..\..\graph-explorer\.venv\Scripts\python.exe" -c "import PySide6" >nul 2>nul
    if not errorlevel 1 set "PY_EXE=%~dp0..\..\graph-explorer\.venv\Scripts\python.exe"
)

if not defined PY_EXE (
    echo No se encontro PySide6 en un entorno virtual. Configurando entorno local...
    if not exist ".venv\Scripts\python.exe" (
        python -m venv .venv
        if errorlevel 1 goto error
    )
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto error
    set "PY_EXE=%~dp0.venv\Scripts\python.exe"
)

"%PY_EXE%" main.py %*
if errorlevel 1 goto error
exit /b 0

:error
echo.
echo Ocurrio un error al ejecutar 01-problema-hormiga.
pause
exit /b 1

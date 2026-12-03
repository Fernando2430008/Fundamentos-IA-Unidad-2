@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

set "PY_EXE="
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -c "import PySide6, numpy, matplotlib" >nul 2>nul
    if not errorlevel 1 set "PY_EXE=%~dp0.venv\Scripts\python.exe"
)
if not defined PY_EXE if exist "..\.venv\Scripts\python.exe" (
    "..\.venv\Scripts\python.exe" -c "import PySide6, numpy, matplotlib" >nul 2>nul
    if not errorlevel 1 set "PY_EXE=%~dp0..\.venv\Scripts\python.exe"
)
if not defined PY_EXE if exist "..\..\arboles-expresiones\.venv\Scripts\python.exe" (
    "..\..\arboles-expresiones\.venv\Scripts\python.exe" -c "import PySide6, numpy, matplotlib" >nul 2>nul
    if not errorlevel 1 set "PY_EXE=%~dp0..\..\arboles-expresiones\.venv\Scripts\python.exe"
)

if not defined PY_EXE (
    call instalar.bat
    if errorlevel 1 exit /b 1
    set "PY_EXE=%~dp0.venv\Scripts\python.exe"
)

"%PY_EXE%" "%~dp0main.py" %*
if errorlevel 1 (
    echo.
    echo Ocurrio un error al ejecutar 04-arboles-expresion.
    pause
    exit /b 1
)
exit /b 0

@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

:menu
cls
echo ============================================================
echo   Fundamentos de IA - Unidad 2 (Lanzador Principal)
echo ============================================================
echo   [1] 01 - Problema de la Hormiga (GUI PySide6)
echo   [2] 01 - Problema de la Hormiga (Demo CLI)
echo   [3] 02 - Visualizador de Grafos (GUI PySide6)
echo   [4] 03 - Laboratorio Evolutivo y N-Reinas
echo   [5] 04 - Arboles de Expresion (GUI PySide6)
echo   [6] Instalar / reparar entorno compartido (.venv)
echo   [7] Ejecutar todas las pruebas (pytest)
echo   [0] Salir
echo ============================================================
set /p op=Elige una opcion: 

if "%op%"=="1" (
    call "%~dp001-problema-hormiga\iniciar.bat"
    goto menu
)
if "%op%"=="2" (
    call "%~dp001-problema-hormiga\iniciar.bat" --cli --preset terrenos_variables --algo all --steps
    pause
    goto menu
)
if "%op%"=="3" (
    call "%~dp002-visualizador-grafos\iniciar.bat"
    goto menu
)
if "%op%"=="4" (
    call "%~dp003-laboratorio-evolutivo\iniciar.bat"
    goto menu
)
if "%op%"=="5" (
    call "%~dp004-arboles-expresion\iniciar.bat"
    goto menu
)
if "%op%"=="6" (
    if not exist ".venv\Scripts\python.exe" python -m venv .venv
    ".venv\Scripts\python.exe" -m pip install -r requirements-dev.txt
    pause
    goto menu
)
if "%op%"=="7" (
    call :run_tests
    pause
    goto menu
)
if "%op%"=="0" exit /b 0
goto menu

:run_tests
set "PY_U2="
if exist ".venv\Scripts\python.exe" set "PY_U2=%~dp0.venv\Scripts\python.exe"
if not defined PY_U2 if exist "..\graph-explorer\.venv\Scripts\python.exe" set "PY_U2=%~dp0..\graph-explorer\.venv\Scripts\python.exe"
if not defined PY_U2 (
    echo Creando .venv en Unidad 2 para ejecutar pruebas...
    python -m venv .venv
    ".venv\Scripts\python.exe" -m pip install -r requirements-dev.txt
    set "PY_U2=%~dp0.venv\Scripts\python.exe"
)
echo --- 01-problema-hormiga ---
pushd "%~dp001-problema-hormiga" && "%PY_U2%" -m pytest -q && popd
echo --- 02-visualizador-grafos ---
pushd "%~dp002-visualizador-grafos" && "%PY_U2%" -m pytest -q && popd
echo --- 03-laboratorio-evolutivo ---
pushd "%~dp003-laboratorio-evolutivo" && "%PY_U2%" -m pytest -q && popd
echo --- 04-arboles-expresion ---
pushd "%~dp004-arboles-expresion" && "%PY_U2%" -m pytest -q && popd
exit /b 0

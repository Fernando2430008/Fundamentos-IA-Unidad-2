@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

set "PY_EXE="
for %%P in (
    "%~dp0.venv\Scripts\python.exe"
    "%~dp0..\.venv\Scripts\python.exe"
    "%~dp0..\..\.venv\Scripts\python.exe"
) do (
    if not defined PY_EXE if exist "%%~P" (
        "%%~P" -c "import numpy, matplotlib" >nul 2>nul
        if not errorlevel 1 set "PY_EXE=%%~P"
    )
)

if not defined PY_EXE (
    echo Configurando entorno local en .venv...
    python -m venv .venv
    if errorlevel 1 goto error
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 goto error
    set "PY_EXE=%~dp0.venv\Scripts\python.exe"
)

if not "%~1"=="" (
    "%PY_EXE%" main.py %*
    if errorlevel 1 goto error
    exit /b 0
)

:menu
cls
echo ============================================================
echo   03 - Laboratorio de Algoritmos Evolutivos
echo ============================================================
echo   [1] Comparar Binario vs Real en Rastrigin (4D, grafica)
echo   [2] Comparar Binario vs Real en Sphere (4D, grafica)
echo   [3] Comparar Binario vs Real en Ackley (3D, grafica)
echo   [4] Funcion multimodal base (1D, representacion binaria)
echo   [5] Resolver N-Reinas (N=8, cruce OX, tablero grafico)
echo   [6] Resolver N-Reinas (N=12, cruce PMX, tablero grafico)
echo   [7] Ejecutar pruebas unitarias (pytest)
echo   [0] Salir
echo ============================================================
set /p op=Elige una opcion: 

if "%op%"=="1" "%PY_EXE%" main.py --mode compare --func rastrigin --dims 4
if "%op%"=="2" "%PY_EXE%" main.py --mode compare --func sphere --dims 4
if "%op%"=="3" "%PY_EXE%" main.py --mode compare --func ackley --dims 3
if "%op%"=="4" "%PY_EXE%" main.py --mode single --func multimodal_base --repr binary
if "%op%"=="5" "%PY_EXE%" n_reinas_ga.py --n 8 --crossover ox
if "%op%"=="6" "%PY_EXE%" n_reinas_ga.py --n 12 --crossover pmx
if "%op%"=="7" "%PY_EXE%" -m pytest -v
if "%op%"=="0" exit /b 0
echo.
pause
goto menu

:error
echo.
echo Ocurrio un error al ejecutar 03-laboratorio-evolutivo.
pause
exit /b 1

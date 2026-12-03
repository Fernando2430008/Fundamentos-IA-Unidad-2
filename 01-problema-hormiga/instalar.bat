@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

if exist "..\.venv\Scripts\python.exe" (
    "..\.venv\Scripts\python.exe" -c "import PySide6" >nul 2>nul
    if not errorlevel 1 (
        echo Ya existe un entorno compartido listo en ..\.venv
        pause
        exit /b 0
    )
)

if not exist ".venv\Scripts\python.exe" (
    echo Creando entorno virtual .venv...
    python -m venv .venv
    if errorlevel 1 goto error
)

echo Instalando dependencias de 01-problema-hormiga...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error

echo.
echo Instalacion completa. Ejecuta iniciar.bat para abrir la aplicacion.
pause
exit /b 0

:error
echo.
echo No se pudo completar la instalacion. Verifica Python 3.11+ y tu conexion a Internet.
pause
exit /b 1

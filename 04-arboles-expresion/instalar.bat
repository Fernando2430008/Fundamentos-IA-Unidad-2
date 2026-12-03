@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 goto error
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error
echo.
echo Instalacion completa. Abre iniciar.bat para ejecutar la aplicacion.
pause
exit /b 0
:error
echo.
echo No se pudo completar la instalacion. Revisa Python 3.11 o superior y tu conexion.
pause
exit /b 1

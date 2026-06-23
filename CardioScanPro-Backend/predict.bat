@echo off
REM Helper script to run predict_image.py using the virtual environment
REM Usage: predict.bat "path/to/image.jpg"

if "%~1"=="" (
    echo Uso: predict.bat "ruta_a_la_imagen.jpg"
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo Error: No se encuentra el entorno virtual .venv
    echo Por favor, asegúrate de estar en la carpeta correcta.
    exit /b 1
)

REM Ejecutar el script usando el python del entorno virtual
".venv\Scripts\python.exe" "scripts\predict_image.py" "%~1"

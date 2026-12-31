@echo off
REM Build standalone .exe for Windows
REM Requires: pip install pyinstaller

echo.
echo  ==========================================
echo   Slime Rancher Mod Converter - Build .EXE
echo  ==========================================
echo.

REM Check if pyinstaller is available
python -m PyInstaller --version >nul 2>&1
if errorlevel 1 (
    echo PyInstaller no encontrado. Instalando...
    pip install pyinstaller
    if errorlevel 1 (
        echo.
        echo ERROR: No se pudo instalar PyInstaller.
        echo Asegurate de tener Python y pip en el PATH.
        pause
        exit /b 1
    )
)

echo Compilando ejecutable standalone...
echo.

python build_exe.py

if errorlevel 1 (
    echo.
    echo Error en la compilacion.
    pause
    exit /b 1
)

echo.
echo ==========================================
echo  ¡LISTO! El .exe esta en: dist\SlimeRancherModConverter.exe
echo ==========================================
echo.
echo Puedes copiar ese .exe a cualquier carpeta y funciona
echo sin necesidad de Python instalado.
echo.
pause
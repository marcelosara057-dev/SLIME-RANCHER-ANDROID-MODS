@echo off
REM Slime Rancher Mod Converter - Windows Launcher
REM Ejecuta: run_converter.bat "ruta\al\mod.zip" [carpeta_salida]

if "%~1"=="" (
    echo.
    echo  Slime Rancher Mod Converter: PC ^> Android (MelonLoader/SRML)
    echo ================================================================
    echo.
    echo Uso: run_converter.bat "ruta\al\mod.zip" [carpeta_salida]
    echo      run_converter.bat "carpeta_del_mod" [carpeta_salida]
    echo.
    echo Ejemplos:
    echo   run_converter.bat "MiMod.zip"
    echo   run_converter.bat "MiMod.zip" "C:\ModsAndroid"
    echo   run_converter.bat "C:\Mods\MiModCarpeta"
    echo.
    echo Arrastra y suelta un archivo .zip, .rar o una carpeta sobre este .bat
    echo.
    pause
    exit /b 1
)

set "INPUT=%~1"
set "OUTPUT=%~2"
if "%OUTPUT%"=="" set "OUTPUT=./converted_mods"

echo.
echo  Convirtiendo: %INPUT%
echo  Salida: %OUTPUT%
echo.

python converter.py "%INPUT%" -o "%OUTPUT%" -v

if errorlevel 1 (
    echo.
    echo Error en la conversion. Revisa los mensajes arriba.
    pause
    exit /b 1
)

echo.
echo Conversion completada con exito!
echo Revisa la carpeta: %OUTPUT%
pause
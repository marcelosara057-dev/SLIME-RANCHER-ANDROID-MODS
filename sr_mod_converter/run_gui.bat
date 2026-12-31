@echo off
REM Slime Rancher Mod Converter - GUI Launcher

echo.
echo  Iniciando interfaz grafica...
echo.

python gui_converter.py

if errorlevel 1 (
    echo.
    echo Error al iniciar la GUI. Asegurate de tener Python instalado con tkinter.
    echo.
    pause
)
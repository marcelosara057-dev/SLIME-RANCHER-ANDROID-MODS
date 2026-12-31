@echo off
REM ==========================================
REM Slime Rancher Mod Toolkit - Build .EXE
REM ==========================================
REM Compila app_main.py a un .exe standalone
REM Requisitos: Python 3.8+ (de python.org, NO Microsoft Store)
REM             pip install pyinstaller pillow
REM ==========================================

echo.
echo  ╔══════════════════════════════════════════╗
echo  ║  Slime Rancher Mod Toolkit - Build EXE  ║
echo  ╚══════════════════════════════════════════╝
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python no encontrado en PATH.
    echo Instala Python desde https://python.org (marca "Add to PATH")
    pause
    exit /b 1
)

echo Python detectado:
python --version
echo.

REM Check pyinstaller
python -m PyInstaller --version >nul 2>&1
if errorlevel 1 (
    echo PyInstaller no encontrado. Instalando...
    pip install pyinstaller pillow
    if errorlevel 1 (
        echo ERROR: No se pudo instalar PyInstaller/Pillow
        pause
        exit /b 1
    )
)

echo.
echo Compilando ejecutable standalone...
echo (esto puede tardar 1-3 minutos)
echo.

REM Build with PyInstaller
python -m PyInstaller ^
    --name=SlimeRancherModToolkit ^
    --onefile ^
    --windowed ^
    --clean ^
    --noconfirm ^
    --add-data="README.md;." ^
    --hidden-import=tkinter ^
    --hidden-import=tkinter.ttk ^
    --hidden-import=tkinter.filedialog ^
    --hidden-import=tkinter.messagebox ^
    --hidden-import=tkinter.scrolledtext ^
    --hidden-import=patoolib ^
    --hidden-import=pyunpack ^
    app_main.py

if errorlevel 1 (
    echo.
    echo ==========================================
    echo  ERROR EN COMPILACION
    echo ==========================================
    echo Revisa los mensajes arriba.
    echo Comun: Falta Java (para APK Patcher) o dependencias.
    pause
    exit /b 1
)

echo.
echo ==========================================
echo  ¡EXITO! Ejecutable creado:
echo ==========================================
echo  dist\SlimeRancherModToolkit.exe
echo.
echo Tamaño aprox: 25-40 MB
echo.
echo Puedes copiar ese .exe a cualquier PC Windows
echo Funciona SIN Python instalado.
echo.
echo NOTA: La pestaña "Asistente APK" requiere Java (JDK 8+)
echo       instalado en el PC donde se EJECUTE el .exe.
echo.
pause
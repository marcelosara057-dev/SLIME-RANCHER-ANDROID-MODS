#!/usr/bin/env python3
"""
Build script to create standalone .exe using PyInstaller
Run: python build_exe.py
"""

import subprocess
import sys
import os
from pathlib import Path

def build_exe():
    project_dir = Path(__file__).parent
    gui_script = project_dir / "gui_converter.py"

    # PyInstaller command for a clean, single-file executable
    cmd = [
        "pyinstaller",
        "--name=SlimeRancherModConverter",
        "--onefile",                    # Single .exe file
        "--windowed",                   # No console window (GUI only)
        "--clean",                      # Clean cache before building
        "--noconfirm",                  # Overwrite without asking
        f"--add-data={project_dir / 'README.md'};.",  # Include README
        f"--icon={project_dir / 'icon.ico'}" if (project_dir / 'icon.ico').exists() else "",
        str(gui_script)
    ]

    # Remove empty icon arg if no icon
    cmd = [c for c in cmd if c]

    print("🔨 Compilando .exe con PyInstaller...")
    print(f"   Comando: {' '.join(cmd)}")

    try:
        result = subprocess.run(cmd, cwd=project_dir, capture_output=True, text=True)
        if result.returncode == 0:
            print("\n✅ ¡Compilación exitosa!")
            exe_path = project_dir / "dist" / "SlimeRancherModConverter.exe"
            print(f"   Ejecutable: {exe_path}")
            print(f"   Tamaño: {exe_path.stat().st_size / (1024*1024):.1f} MB")
            return True
        else:
            print(f"\n❌ Error en compilación:")
            print(result.stderr)
            return False
    except FileNotFoundError:
        print("\n❌ PyInstaller no encontrado. Instálalo con:")
        print("   pip install pyinstaller")
        return False
    except Exception as e:
        print(f"\n❌ Error: {e}")
        return False

if __name__ == "__main__":
    success = build_exe()
    sys.exit(0 if success else 1)
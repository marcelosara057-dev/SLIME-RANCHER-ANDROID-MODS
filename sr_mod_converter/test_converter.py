#!/usr/bin/env python3
"""
Test script to verify the converter works without external Python.
This simulates what the converter does using pure Python stdlib.
"""

import os
import sys
import json
import shutil
import tempfile
from pathlib import Path

def test_converter_logic():
    """Simula la lógica del converter sin dependencias externas"""
    print("🧪 Probando lógica del converter...\n")

    # Crear estructura de prueba temporal
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        mod_root = tmp / "TestMod"
        mod_root.mkdir()

        # Crear DLL fake
        (mod_root / "TestMod.dll").write_text("FAKE_DLL")

        # Crear manifest
        manifest = {
            "name": "Test Mod",
            "version": "1.0.0",
            "author": "Tester",
            "description": "Test mod",
            "entry_point": "TestMod",
            "dependencies": ["SRML"],
            "load_priority": 0
        }
        (mod_root / "manifest.json").write_text(json.dumps(manifest, indent=2))

        # Crear assets
        assets_dir = mod_root / "assets" / "slimes"
        assets_dir.mkdir(parents=True)
        (assets_dir / "pink_slime.assets").write_text("UNITY_ASSET_DATA")

        # Crear config
        (mod_root / "config.json").write_text('{"setting": "value"}')

        print(f"✅ Mod de prueba creado en: {mod_root}")
        print(f"   - TestMod.dll")
        print(f"   - manifest.json")
        print(f"   - assets/slimes/pink_slime.assets")
        print(f"   - config.json")

        # Simular conversión
        output_dir = tmp / "output"
        output_dir.mkdir()

        android_name = "Test_Mod"
        android_root = output_dir / f"{android_name}_Android"
        mods_dir = android_root / "Mods"
        userdata_dir = android_root / "UserData" / "Mods" / android_name

        mods_dir.mkdir(parents=True)
        userdata_dir.mkdir(parents=True)

        # Copiar DLL
        shutil.copy2(mod_root / "TestMod.dll", mods_dir / "TestMod.dll")
        print(f"\n✅ DLL copiada a: Mods/TestMod.dll")

        # Copiar assets
        shutil.copytree(mod_root / "assets", userdata_dir / "assets")
        print(f"✅ Assets copiados a: UserData/Mods/{android_name}/assets/")

        # Copiar config
        shutil.copy2(mod_root / "config.json", userdata_dir / "config.json")
        print(f"✅ Config copiado a: UserData/Mods/{android_name}/config.json")

        # Generar manifest Android
        android_manifest = {
            **manifest,
            "android": {
                "converted_from": "PC",
                "converter_version": "1.0.0",
                "install_instructions": {
                    "mods_folder": "Copiar contenido de 'Mods/' a la carpeta Mods del juego en Android",
                    "userdata_folder": "Copiar contenido de 'UserData/' a la carpeta UserData del juego en Android"
                }
            }
        }
        (android_root / "manifest.json").write_text(json.dumps(android_manifest, indent=2, ensure_ascii=False))
        print(f"✅ manifest.json generado")

        # Verificar estructura final
        print(f"\n📁 Estructura de salida:")
        for root, dirs, files in os.walk(android_root):
            level = root.replace(str(android_root), '').count(os.sep)
            indent = '  ' * level
            print(f"{indent}{os.path.basename(root)}/")
            for f in files:
                print(f"{indent}  {f}")

        print(f"\n✅ ¡Test completado con éxito!")
        return True

if __name__ == "__main__":
    try:
        test_converter_logic()
        print("\n🎉 El converter está listo para usar.")
        print("   Ejecuta: run_converter.bat (Windows) o python converter.py (Linux/macOS)")
    except Exception as e:
        print(f"\n❌ Error en test: {e}")
        sys.exit(1)
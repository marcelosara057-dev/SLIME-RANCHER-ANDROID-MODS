#!/usr/bin/env python3
"""
Slime Rancher Mod Converter: PC → Android (MelonLoader/SRML)

Convierte mods de PC (.dll + assets) a estructura compatible con
puertos de Android que usan MelonLoader + SRML.
"""

import os
import sys
import json
import shutil
import zipfile
import tarfile
import argparse
import tempfile
from pathlib import Path
from typing import Optional, Dict, Any, List

try:
    import patoolib
    HAS_PATOOL = True
except ImportError:
    HAS_PATOOL = False

try:
    from pyunpack import Archive
    HAS_PYUNPACK = True
except ImportError:
    HAS_PYUNPACK = False


class ModConverter:
    def __init__(self, verbose: bool = False):
        self.verbose = verbose
        self.temp_dirs: List[Path] = []

    def log(self, msg: str):
        if self.verbose:
            print(f"  [DEBUG] {msg}")

    def extract_archive(self, archive_path: Path, extract_to: Path) -> bool:
        """Extrae un archivo comprimido (ZIP, RAR, 7z, tar.gz, etc.)"""
        self.log(f"Extrayendo {archive_path} → {extract_to}")

        # ZIP nativo
        if archive_path.suffix.lower() == '.zip':
            try:
                with zipfile.ZipFile(archive_path, 'r') as zf:
                    zf.extractall(extract_to)
                return True
            except Exception as e:
                self.log(f"Error con zipfile: {e}")

        # TAR nativo
        if archive_path.suffix.lower() in ('.tar', '.gz', '.tgz', '.tar.gz'):
            try:
                with tarfile.open(archive_path, 'r:*') as tf:
                    tf.extractall(extract_to)
                return True
            except Exception as e:
                self.log(f"Error con tarfile: {e}")

        # RAR, 7z, etc. via patoolib/pyunpack
        if HAS_PATOOL:
            try:
                patoolib.extract_archive(str(archive_path), outdir=str(extract_to))
                return True
            except Exception as e:
                self.log(f"Error con patoolib: {e}")

        if HAS_PYUNPACK:
            try:
                Archive(str(archive_path)).extractall(str(extract_to))
                return True
            except Exception as e:
                self.log(f"Error con pyunpack: {e}")

        return False

    def find_mod_root(self, search_dir: Path) -> Optional[Path]:
        """Encuentra la carpeta raíz del mod (donde está el .dll principal)"""
        dll_files = list(search_dir.rglob("*.dll"))
        if not dll_files:
            return None

        # Priorizar DLLs que no sean de dependencias comunes
        priority_dlls = [d for d in dll_files if not any(x in d.name.lower() for x in
                           ['mono', 'system.', 'mscorlib', 'unityengine', 'unity.', 'newtonsoft', '0harmony'])]

        target_dll = priority_dlls[0] if priority_dlls else dll_files[0]
        return target_dll.parent

    def parse_manifest(self, mod_root: Path) -> Dict[str, Any]:
        """Lee o genera manifest.json"""
        manifest_path = mod_root / "manifest.json"
        if manifest_path.exists():
            try:
                with open(manifest_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception:
                pass

        # Generar manifest básico desde el DLL principal
        dll_files = list(mod_root.glob("*.dll"))
        main_dll = dll_files[0] if dll_files else None

        return {
            "name": mod_root.name,
            "version": "1.0.0",
            "author": "Unknown",
            "description": f"Converted from PC mod: {mod_root.name}",
            "entry_point": main_dll.stem if main_dll else mod_root.name,
            "dependencies": ["SRML"],
            "load_priority": 0
        }

    def find_assets(self, mod_root: Path) -> List[Path]:
        """Encuentra assets de Unity en el mod"""
        assets = []
        for ext in ['.assets', '.resS', '.resource', '.bundle', '.dat']:
            assets.extend(mod_root.rglob(f"*{ext}"))
        return assets

    def convert(self, input_path: Path, output_dir: Path) -> bool:
        """Convierte el mod de PC a formato Android"""
        print(f"\n🔄 Convirtiendo: {input_path.name}")

        # 1. Preparar directorio de trabajo
        if input_path.is_file():
            # Es un archivo comprimido - extraer a temp
            work_dir = Path(tempfile.mkdtemp(prefix="sr_mod_"))
            self.temp_dirs.append(work_dir)

            if not self.extract_archive(input_path, work_dir):
                print("  ❌ No se pudo extraer el archivo. Formatos soportados: ZIP, RAR, 7z, TAR.GZ")
                return False

            mod_root = self.find_mod_root(work_dir)
            if not mod_root:
                print("  ❌ No se encontró ningún .dll en el archivo extraído")
                return False
        else:
            # Es una carpeta
            mod_root = self.find_mod_root(input_path)
            if not mod_root:
                print("  ❌ No se encontró ningún .dll en la carpeta")
                return False

        print(f"  📁 Raíz del mod detectada: {mod_root.relative_to(work_dir if input_path.is_file() else input_path)}")

        # 2. Leer/generar manifest
        manifest = self.parse_manifest(mod_root)
        print(f"  📋 Mod: {manifest.get('name', 'Unknown')} v{manifest.get('version', '1.0.0')}")

        # 3. Encontrar DLLs principales (excluir dependencias)
        all_dlls = list(mod_root.glob("*.dll"))
        main_dlls = [d for d in all_dlls if not any(x in d.name.lower() for x in
                    ['0harmony', 'mono.', 'system.', 'mscorlib', 'unityengine', 'unity.', 'newtonsoft'])]

        if not main_dlls and all_dlls:
            main_dlls = all_dlls  # Fallback: usar todos si no hay "principales"

        print(f"  📦 DLLs principales: {[d.name for d in main_dlls]}")

        # 4. Encontrar assets
        assets = self.find_assets(mod_root)
        if assets:
            print(f"  🎨 Assets encontrados: {len(assets)} archivo(s)")

        # 5. Crear estructura de salida Android
        android_mod_name = manifest.get('name', mod_root.name).replace(' ', '_')
        android_root = output_dir / f"{android_mod_name}_Android"

        # Limpiar si existe
        if android_root.exists():
            shutil.rmtree(android_root)

        # Estructura para MelonLoader/SRML en Android
        mods_dir = android_root / "Mods"
        userdata_mods_dir = android_root / "UserData" / "Mods" / android_mod_name

        mods_dir.mkdir(parents=True)
        userdata_mods_dir.mkdir(parents=True)

        # 6. Copiar DLLs a Mods/
        for dll in main_dlls:
            dest = mods_dir / dll.name
            shutil.copy2(dll, dest)
            print(f"  ✅ Copiado: {dll.name} → Mods/")

        # 7. Copiar assets a UserData/Mods/<ModName>/
        for asset in assets:
            rel_path = asset.relative_to(mod_root)
            dest = userdata_mods_dir / rel_path
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(asset, dest)
            print(f"  ✅ Copiado: {rel_path} → UserData/Mods/{android_mod_name}/")

        # 8. Copiar otros archivos útiles (configs, etc.)
        for ext in ['.json', '.cfg', '.config', '.txt', '.xml']:
            for f in mod_root.glob(f"*{ext}"):
                if f.name != 'manifest.json':
                    dest = userdata_mods_dir / f.name
                    shutil.copy2(f, dest)
                    print(f"  ✅ Copiado: {f.name} → UserData/Mods/{android_mod_name}/")

        # 9. Generar manifest.json adaptado para Android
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

        manifest_out = android_root / "manifest.json"
        with open(manifest_out, 'w', encoding='utf-8') as f:
            json.dump(android_manifest, f, indent=2, ensure_ascii=False)
        print(f"  ✅ Generado: manifest.json")

        # 10. Crear README de instalación
        readme_content = f"""# {manifest.get('name', android_mod_name)} - Versión Android

## Instalación en Android (MelonLoader + SRML)

### Requisitos previos
- Slime Rancher port para Android con **MelonLoader** instalado
- **SRML** (Slime Rancher Mod Loader) en la carpeta `Mods/`

### Pasos
1. Copia la carpeta `Mods/` a la carpeta `Mods/` del juego en Android
   - Ruta típica: `/storage/emulated/0/Android/data/com.MonomiPark.SlimeRancher/files/Mods/`

2. Copia la carpeta `UserData/` a la carpeta `UserData/` del juego en Android
   - Ruta típica: `/storage/emulated/0/Android/data/com.MonomiPark.SlimeRancher/files/UserData/`

### Estructura resultante en Android
```
Mods/
  └── {main_dlls[0].name if main_dlls else 'ModName.dll'}
UserData/
  └── Mods/
      └── {android_mod_name}/
          ├── (assets y configs)
```

### Notas
- Mod convertido automáticamente desde la versión de PC
- Si el mod no funciona, verifica que el puerto Android use la misma versión de Unity que PC
- Mods con código nativo (C++) **no funcionarán** en Android
"""
        readme_path = android_root / "INSTALACION_ANDROID.md"
        with open(readme_path, 'w', encoding='utf-8') as f:
            f.write(readme_content)
        print(f"  ✅ Generado: INSTALACION_ANDROID.md")

        print(f"\n✅ ¡Conversión completada!")
        print(f"   Salida: {android_root}")
        print(f"\n📱 Para instalar en Android, sigue las instrucciones en INSTALACION_ANDROID.md")

        return True

    def cleanup(self):
        for d in self.temp_dirs:
            try:
                shutil.rmtree(d)
            except Exception:
                pass


def main():
    parser = argparse.ArgumentParser(
        description="Slime Rancher Mod Converter: PC → Android (MelonLoader/SRML)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ejemplos:
  python converter.py "MiMod.zip" -o ./salida
  python converter.py "carpeta_mod" -o ./salida -v
  python converter.py "mod.rar"  # Salida en ./converted_mods/
        """
    )
    parser.add_argument("input", help="Archivo del mod (.zip, .rar, .7z, .tar.gz) o carpeta del mod")
    parser.add_argument("-o", "--output", default="./converted_mods",
                       help="Directorio de salida (default: ./converted_mods)")
    parser.add_argument("-v", "--verbose", action="store_true", help="Salida detallada")

    args = parser.parse_args()

    input_path = Path(args.input).resolve()
    output_dir = Path(args.output).resolve()

    if not input_path.exists():
        print(f"❌ Error: '{input_path}' no existe")
        return 1

    output_dir.mkdir(parents=True, exist_ok=True)

    converter = ModConverter(verbose=args.verbose)
    try:
        success = converter.convert(input_path, output_dir)
        return 0 if success else 1
    finally:
        converter.cleanup()


if __name__ == "__main__":
    sys.exit(main())
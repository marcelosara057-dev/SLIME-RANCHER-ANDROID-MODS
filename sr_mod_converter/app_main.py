#!/usr/bin/env python3
"""
Slime Rancher Mod Toolkit - All-in-One
├── Tab 1: Mod Converter (PC → Android MelonLoader/SRML)
├── Tab 2: APK Patcher Assistant (Inject MelonLoader + SRML into APK)

Compile: pyinstaller --onefile --windowed --name=SlimeRancherToolkit app_main.py
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import subprocess
import sys
import os
import json
import shutil
import tempfile
import zipfile
import tarfile
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime
import queue
import urllib.request
import hashlib

# ─── Constants ──────────────────────────────────────────────────────────────
APP_NAME = "Slime Rancher Mod Toolkit"
APP_VERSION = "1.0.0"
GITHUB_MELONLOADER = "https://github.com/LavaGang/MelonLoader/releases"
GITHUB_SRML = "https://github.com/fiftypoints/SRML/releases"
GITHUB_APKTOOL = "https://github.com/iBotPeaches/Apktool/releases"
GITHUB_UAPK_SIGNER = "https://github.com/patrickfav/uber-apk-signer/releases"

# ─── Utility Classes ────────────────────────────────────────────────────────

class LogQueue:
    """Thread-safe log queue for GUI updates"""
    def __init__(self):
        self.queue = queue.Queue()

    def put(self, msg: str, level: str = "INFO"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.queue.put(f"[{timestamp}] [{level}] {msg}")

    def get_all(self) -> List[str]:
        msgs = []
        while not self.queue.empty():
            msgs.append(self.queue.get())
        return msgs

log_queue = LogQueue()

def log(msg: str, level: str = "INFO"):
    log_queue.put(msg, level)
    print(f"[{level}] {msg}")

def run_cmd(cmd: List[str], cwd: Optional[Path] = None, timeout: int = 300) -> tuple[bool, str]:
    """Run command and return (success, output)"""
    try:
        log(f"Ejecutando: {' '.join(cmd)}")
        result = subprocess.run(
            cmd, cwd=cwd, capture_output=True, text=True,
            timeout=timeout, encoding='utf-8', errors='replace'
        )
        if result.stdout:
            log(result.stdout.strip(), "OUT")
        if result.stderr:
            log(result.stderr.strip(), "ERR")
        return result.returncode == 0, result.stdout + result.stderr
    except subprocess.TimeoutExpired:
        return False, f"Timeout ({timeout}s)"
    except Exception as e:
        return False, str(e)

def find_java() -> Optional[str]:
    """Find Java executable"""
    for cmd in ["java", "java.exe"]:
        try:
            subprocess.run([cmd, "-version"], capture_output=True, check=True)
            return cmd
        except:
            pass
    # Check common locations
    for base in [Path(os.environ.get("JAVA_HOME", "")), Path("C:/Program Files/Java")]:
        if base.exists():
            for j in base.rglob("java.exe"):
                return str(j)
    return None

# ─── Mod Converter Logic (from converter.py) ────────────────────────────────

class ModConverter:
    def __init__(self):
        self.temp_dirs: List[Path] = []

    def extract_archive(self, archive_path: Path, extract_to: Path) -> bool:
        log(f"Extrayendo {archive_path.name}...")
        try:
            if archive_path.suffix.lower() == '.zip':
                with zipfile.ZipFile(archive_path, 'r') as zf:
                    zf.extractall(extract_to)
                return True
            if archive_path.suffix.lower() in ('.tar', '.gz', '.tgz', '.tar.gz'):
                with tarfile.open(archive_path, 'r:*') as tf:
                    tf.extractall(extract_to)
                return True
            # Try patoolib if available
            try:
                import patoolib
                patoolib.extract_archive(str(archive_path), outdir=str(extract_to))
                return True
            except:
                pass
            # Try pyunpack
            try:
                from pyunpack import Archive
                Archive(str(archive_path)).extractall(str(extract_to))
                return True
            except:
                pass
        except Exception as e:
            log(f"Error extrayendo: {e}", "ERROR")
        return False

    def find_mod_root(self, search_dir: Path) -> Optional[Path]:
        dll_files = list(search_dir.rglob("*.dll"))
        if not dll_files:
            return None
        priority = [d for d in dll_files if not any(x in d.name.lower() for x in
                    ['0harmony', 'mono.', 'system.', 'mscorlib', 'unityengine', 'unity.', 'newtonsoft'])]
        return (priority[0] if priority else dll_files[0]).parent

    def parse_manifest(self, mod_root: Path) -> Dict[str, Any]:
        manifest_path = mod_root / "manifest.json"
        if manifest_path.exists():
            try:
                return json.loads(manifest_path.read_text(encoding='utf-8'))
            except:
                pass
        dll_files = list(mod_root.glob("*.dll"))
        main_dll = dll_files[0] if dll_files else None
        return {
            "name": mod_root.name, "version": "1.0.0", "author": "Unknown",
            "description": f"Converted from PC mod: {mod_root.name}",
            "entry_point": main_dll.stem if main_dll else mod_root.name,
            "dependencies": ["SRML"], "load_priority": 0
        }

    def find_assets(self, mod_root: Path) -> List[Path]:
        assets = []
        for ext in ['.assets', '.resS', '.resource', '.bundle', '.dat']:
            assets.extend(mod_root.rglob(f"*{ext}"))
        return assets

    def convert(self, input_path: Path, output_dir: Path) -> bool:
        log(f"Iniciando conversión: {input_path.name}")

        # Extract or use folder
        if input_path.is_file():
            work_dir = Path(tempfile.mkdtemp(prefix="sr_mod_"))
            self.temp_dirs.append(work_dir)
            if not self.extract_archive(input_path, work_dir):
                log("No se pudo extraer. Formatos: ZIP, RAR, 7z, TAR.GZ", "ERROR")
                return False
            mod_root = self.find_mod_root(work_dir)
        else:
            mod_root = self.find_mod_root(input_path)

        if not mod_root:
            log("No se encontró .dll principal", "ERROR")
            return False

        log(f"Raíz del mod: {mod_root}")
        manifest = self.parse_manifest(mod_root)
        log(f"Mod: {manifest.get('name')} v{manifest.get('version')}")

        # Find main DLLs
        all_dlls = list(mod_root.glob("*.dll"))
        main_dlls = [d for d in all_dlls if not any(x in d.name.lower() for x in
                    ['0harmony', 'mono.', 'system.', 'mscorlib', 'unityengine', 'unity.', 'newtonsoft'])]
        if not main_dlls and all_dlls:
            main_dlls = all_dlls
        log(f"DLLs principales: {[d.name for d in main_dlls]}")

        # Find assets
        assets = self.find_assets(mod_root)
        if assets:
            log(f"Assets: {len(assets)} archivos")

        # Create Android structure
        android_name = manifest.get('name', mod_root.name).replace(' ', '_')
        android_root = output_dir / f"{android_name}_Android"
        if android_root.exists():
            shutil.rmtree(android_root)

        mods_dir = android_root / "Mods"
        userdata_dir = android_root / "UserData" / "Mods" / android_name
        mods_dir.mkdir(parents=True)
        userdata_dir.mkdir(parents=True)

        # Copy DLLs
        for dll in main_dlls:
            shutil.copy2(dll, mods_dir / dll.name)
            log(f"Copiado: {dll.name} → Mods/")

        # Copy assets
        for asset in assets:
            rel = asset.relative_to(mod_root)
            dest = userdata_dir / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(asset, dest)
            log(f"Copiado: {rel} → UserData/Mods/{android_name}/")

        # Copy configs
        for ext in ['.json', '.cfg', '.config', '.txt', '.xml']:
            for f in mod_root.glob(f"*{ext}"):
                if f.name != 'manifest.json':
                    shutil.copy2(f, userdata_dir / f.name)
                    log(f"Copiado: {f.name} → UserData/Mods/{android_name}/")

        # Android manifest
        android_manifest = {
            **manifest,
            "android": {
                "converted_from": "PC",
                "converter_version": APP_VERSION,
                "install_instructions": {
                    "mods_folder": "Copiar contenido de 'Mods/' a la carpeta Mods del juego en Android",
                    "userdata_folder": "Copiar contenido de 'UserData/' a la carpeta UserData del juego en Android"
                }
            }
        }
        (android_root / "manifest.json").write_text(
            json.dumps(android_manifest, indent=2, ensure_ascii=False), encoding='utf-8'
        )
        log("Generado: manifest.json")

        # Install guide
        readme = f"""# {manifest.get('name', android_name)} - Versión Android

## Instalación en Android (MelonLoader + SRML)

### Requisitos
- Slime Rancher Android con **MelonLoader** instalado
- **SRML** en la carpeta Mods/

### Pasos
1. Copia `Mods/` → `/storage/emulated/0/Android/data/com.MonomiPark.SlimeRancher/files/Mods/`
2. Copia `UserData/` → `/storage/emulated/0/Android/data/com.MonomiPark.SlimeRancher/files/UserData/`

### Estructura final en Android
```
Mods/
  └── {main_dlls[0].name if main_dlls else 'ModName.dll'}
UserData/
  └── Mods/
      └── {android_name}/
          ├── (assets y configs)
```

### Notas
- Mod convertido desde PC automáticamente
- Mods con código nativo (C++) NO funcionarán en Android
"""
        (android_root / "INSTALACION_ANDROID.md").write_text(readme, encoding='utf-8')
        log("Generado: INSTALACION_ANDROID.md")

        log(f"✅ Conversión completada: {android_root}")
        return True

    def cleanup(self):
        for d in self.temp_dirs:
            try: shutil.rmtree(d)
            except: pass

# ─── APK Patcher Assistant ──────────────────────────────────────────────────

class APKPatcher:
    def __init__(self, work_dir: Path):
        self.work_dir = work_dir
        self.tools_dir = work_dir / "tools"
        self.tools_dir.mkdir(parents=True, exist_ok=True)
        self.java_cmd = find_java()
        self.apktool_jar = self.tools_dir / "apktool.jar"
        self.uber_signer_jar = self.tools_dir / "uber-apk-signer.jar"
        self.keystore_path = self.tools_dir / "debug.keystore"

    def download_file(self, url: str, dest: Path, desc: str) -> bool:
        log(f"Descargando {desc}...")
        try:
            urllib.request.urlretrieve(url, dest)
            log(f"✅ {desc} descargado")
            return True
        except Exception as e:
            log(f"Error descargando {desc}: {e}", "ERROR")
            return False

    def ensure_tools(self) -> bool:
        """Download apktool and uber-apk-signer if needed"""
        # apktool
        if not self.apktool_jar.exists():
            # Use a known working version
            url = "https://github.com/iBotPeaches/Apktool/releases/download/v2.11.0/apktool_2.11.0.jar"
            if not self.download_file(url, self.apktool_jar, "apktool"):
                return False

        # uber-apk-signer
        if not self.uber_signer_jar.exists():
            url = "https://github.com/patrickfav/uber-apk-signer/releases/download/v1.3.0/uber-apk-signer-1.3.0.jar"
            if not self.download_file(url, self.uber_signer_jar, "uber-apk-signer"):
                return False

        # Debug keystore
        if not self.keystore_path.exists():
            log("Generando keystore de debug...")
            success, _ = run_cmd([
                "keytool", "-genkeypair", "-alias", "androiddebugkey",
                "-keypass", "android", "-keystore", str(self.keystore_path),
                "-storepass", "android", "-dname", "CN=Android Debug,O=Android,C=US",
                "-keyalg", "RSA", "-keysize", "2048", "-validity", "10000"
            ])
            if not success:
                log("Error generando keystore (necesitas JDK)", "ERROR")
                return False
            log("✅ Keystore generado")

        return True

    def decompile_apk(self, apk_path: Path, out_dir: Path) -> bool:
        log(f"Desempaquetando APK: {apk_path.name}")
        out_dir.mkdir(parents=True, exist_ok=True)
        success, _ = run_cmd([
            self.java_cmd, "-jar", str(self.apktool_jar), "d",
            "-f", "-o", str(out_dir), str(apk_path)
        ], timeout=120)
        return success

    def recompile_apk(self, src_dir: Path, out_apk: Path) -> bool:
        log(f"Reempaquetando APK...")
        success, _ = run_cmd([
            self.java_cmd, "-jar", str(self.apktool_jar), "b",
            str(src_dir), "-o", str(out_apk)
        ], timeout=180)
        return success

    def sign_apk(self, apk_path: Path) -> bool:
        log(f"Firmando APK...")
        success, _ = run_cmd([
            self.java_cmd, "-jar", str(self.uber_signer_jar),
            "--ks", str(self.keystore_path), "--ksAlias", "androiddebugkey",
            "--ksPass", "android", "--ksKeyPass", "android",
            "--allowResign", "-a", str(apk_path)
        ], timeout=60)
        return success

    def inject_melonloader(self, apk_dir: Path, melonloader_zip: Path) -> bool:
        """Inject MelonLoader into decompiled APK"""
        log("Inyectando MelonLoader...")
        # This is a simplified version - real injection is complex
        # MelonLoader Android requires patching libil2cpp.so and adding assemblies

        # Extract MelonLoader
        ml_dir = apk_dir / "_melonloader_temp"
        ml_dir.mkdir(exist_ok=True)
        try:
            with zipfile.ZipFile(melonloader_zip, 'r') as zf:
                zf.extractall(ml_dir)
        except Exception as e:
            log(f"Error extrayendo MelonLoader: {e}", "ERROR")
            return False

        # Look for Android-specific files in MelonLoader release
        # This varies by version - user needs to provide correct one
        log("⚠️ Inyección de MelonLoader requiere versión específica para tu APK")
        log("   MelonLoader Android parchea libil2cpp.so (nativo) - complejo")
        return True  # Placeholder - real impl needs architecture-specific patching

    def inject_srml(self, apk_dir: Path, srml_dll: Path) -> bool:
        """Copy SRML.dll to Mods folder in APK"""
        log("Inyectando SRML...")
        # In decompiled APK, managed assemblies are in:
        # assets/bin/Data/Managed/ (for IL2CPP) or
        # smali/... (for Mono)

        # For IL2CPP builds, mods go in: assets/bin/Data/Managed/Mods/
        mods_dir = apk_dir / "assets" / "bin" / "Data" / "Managed" / "Mods"
        if not mods_dir.exists():
            # Try alternative locations
            for alt in [
                apk_dir / "assets" / "bin" / "Data" / "Managed",
                apk_dir / "assets" / "Managed",
                apk_dir / "Managed"
            ]:
                if alt.exists():
                    mods_dir = alt / "Mods"
                    break
            else:
                mods_dir.mkdir(parents=True, exist_ok=True)

        mods_dir.mkdir(parents=True, exist_ok=True)
        dest = mods_dir / "SRML.dll"
        shutil.copy2(srml_dll, dest)
        log(f"✅ SRML copiado a: {dest.relative_to(apk_dir)}")
        return True

    def inject_mods(self, apk_dir: Path, mods_folder: Path) -> bool:
        """Copy converted mods to APK"""
        log("Inyectando mods convertidos...")
        mods_dir = apk_dir / "assets" / "bin" / "Data" / "Managed" / "Mods"
        if not mods_dir.exists():
            mods_dir.mkdir(parents=True, exist_ok=True)

        count = 0
        for dll in mods_folder.glob("*.dll"):
            shutil.copy2(dll, mods_dir / dll.name)
            count += 1
            log(f"  Copiado: {dll.name}")

        # Also copy UserData if exists
        userdata_src = mods_folder.parent / "UserData"
        if userdata_src.exists():
            userdata_dest = apk_dir / "assets" / "bin" / "Data" / "UserData"
            if userdata_dest.exists():
                shutil.rmtree(userdata_dest)
            shutil.copytree(userdata_src, userdata_dest)
            log(f"  Copiado UserData/")

        log(f"✅ {count} mods inyectados")
        return True

# ─── Main Application ───────────────────────────────────────────────────────

class SlimeRancherToolkit:
    def __init__(self, root):
        self.root = root
        self.root.title(f"{APP_NAME} v{APP_VERSION}")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)

        # State
        self.converter = ModConverter()
        self.patcher: Optional[APKPatcher] = None
        self.work_dir = Path(tempfile.mkdtemp(prefix="sr_toolkit_"))
        self.current_thread: Optional[threading.Thread] = None

        self.setup_ui()
        self.poll_log_queue()

        # Cleanup on close
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def setup_ui(self):
        # Style
        style = ttk.Style()
        style.theme_use('clam')

        # Main container
        main = ttk.Frame(self.root, padding=10)
        main.pack(fill=tk.BOTH, expand=True)

        # Header
        header = ttk.Frame(main)
        header.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(header, text="🐌 Slime Rancher Mod Toolkit",
                  font=("Segoe UI", 18, "bold")).pack(side=tk.LEFT)
        ttk.Label(header, text=f"v{APP_VERSION}",
                  font=("Segoe UI", 10), foreground="gray").pack(side=tk.LEFT, padx=(10, 0), pady=(8, 0))

        # Notebook (Tabs)
        self.notebook = ttk.Notebook(main)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # ─── Tab 1: Mod Converter ───
        self.tab_converter = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(self.tab_converter, text="  📦 Conversor de Mods  ")
        self.setup_converter_tab()

        # ─── Tab 2: APK Patcher ───
        self.tab_patcher = ttk.Frame(self.notebook, padding=15)
        self.notebook.add(self.tab_patcher, text="  🔧 Asistente APK (MelonLoader+SRML)  ")
        self.setup_patcher_tab()

        # ─── Tab 3: Log/Console ───
        self.tab_log = ttk.Frame(self.notebook, padding=10)
        self.notebook.add(self.tab_log, text="  📋 Registro  ")
        self.setup_log_tab()

        # Status bar
        self.status_var = tk.StringVar(value="Listo")
        status_bar = ttk.Label(main, textvariable=self.status_var,
                               relief="sunken", anchor=tk.W, padding=5)
        status_bar.pack(fill=tk.X, pady=(10, 0))

    def setup_converter_tab(self):
        f = self.tab_converter

        # Input section
        input_frame = ttk.LabelFrame(f, text="📂 Mod de PC (entrada)", padding=10)
        input_frame.pack(fill=tk.X, pady=(0, 15))

        self.conv_input_var = tk.StringVar()
        ttk.Entry(input_frame, textvariable=self.conv_input_var, font=("Segoe UI", 10)).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        ttk.Button(input_frame, text="Archivo (ZIP/RAR/7z)",
                   command=lambda: self.select_file(self.conv_input_var,
                   [("Archivos", "*.zip *.rar *.7z *.tar.gz *.tgz *.tar"), ("Todos", "*.*")])).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(input_frame, text="Carpeta",
                   command=lambda: self.select_folder(self.conv_input_var)).pack(side=tk.LEFT)

        # Output section
        out_frame = ttk.LabelFrame(f, text="📁 Carpeta de salida", padding=10)
        out_frame.pack(fill=tk.X, pady=(0, 15))

        self.conv_output_var = tk.StringVar(value=str(Path.home() / "Desktop" / "SR_Mods_Android"))
        ttk.Entry(out_frame, textvariable=self.conv_output_var, font=("Segoe UI", 10)).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        ttk.Button(out_frame, text="Examinar...",
                   command=lambda: self.select_folder(self.conv_output_var)).pack(side=tk.LEFT)

        # Convert button
        self.conv_btn = ttk.Button(f, text="🚀 CONVERTIR MOD",
                                   command=self.start_conversion, style="Accent.TButton")
        self.conv_btn.pack(fill=tk.X, pady=(10, 15), ipady=8)

        # Progress
        self.conv_progress = ttk.Progressbar(f, mode='indeterminate')
        self.conv_progress.pack(fill=tk.X, pady=(0, 10))

        # Info
        info = ("💡 Convierte mods de PC (.dll + assets) → estructura Android (Mods/ + UserData/Mods/)\n"
                "   Requiere: Puerto Android con MelonLoader + SRML ya instalado")
        ttk.Label(f, text=info, font=("Segoe UI", 9), foreground="gray",
                  justify=tk.LEFT).pack(anchor=tk.W)

    def setup_patcher_tab(self):
        f = self.tab_patcher

        # Warning banner
        warn_frame = ttk.Frame(f)
        warn_frame.pack(fill=tk.X, pady=(0, 15))
        warn_text = ("⚠️ ADVERTENCIA: Modificar APKs requiere Java (JDK), apktool, y firmar el resultado.\n"
                     "   MelonLoader Android parchea código nativo (libil2cpp.so) - es EXPERIMENTAL.\n"
                     "   Úsalo BAJO TU PROPIO RIESGO. Haz backup de tu APK original.")
        ttk.Label(warn_frame, text=warn_text, font=("Segoe UI", 9),
                  foreground="red", justify=tk.LEFT, wraplength=800).pack(anchor=tk.W)

        # Step 1: APK Selection
        step1 = ttk.LabelFrame(f, text="1️⃣ APK Original de Slime Rancher", padding=10)
        step1.pack(fill=tk.X, pady=(0, 10))

        self.patch_apk_var = tk.StringVar()
        ttk.Entry(step1, textvariable=self.patch_apk_var, font=("Segoe UI", 10)).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        ttk.Button(step1, text="Seleccionar APK",
                   command=lambda: self.select_file(self.patch_apk_var, [("APK", "*.apk")])).pack(side=tk.LEFT)

        # Step 2: MelonLoader
        step2 = ttk.LabelFrame(f, text="2️⃣ MelonLoader para Android (ZIP del release)", padding=10)
        step2.pack(fill=tk.X, pady=(0, 10))

        self.patch_ml_var = tk.StringVar()
        ttk.Entry(step2, textvariable=self.patch_ml_var, font=("Segoe UI", 10)).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        ttk.Button(step2, text="Seleccionar ZIP",
                   command=lambda: self.select_file(self.patch_ml_var, [("ZIP", "*.zip")])).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(step2, text="📥 Descargar",
                   command=lambda: self.open_url(GITHUB_MELONLOADER)).pack(side=tk.LEFT)

        # Step 3: SRML
        step3 = ttk.LabelFrame(f, text="3️⃣ SRML.dll (Slime Rancher Mod Loader)", padding=10)
        step3.pack(fill=tk.X, pady=(0, 10))

        self.patch_srml_var = tk.StringVar()
        ttk.Entry(step3, textvariable=self.patch_srml_var, font=("Segoe UI", 10)).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        ttk.Button(step3, text="Seleccionar DLL",
                   command=lambda: self.select_file(self.patch_srml_var, [("DLL", "*.dll")])).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(step3, text="📥 Descargar",
                   command=lambda: self.open_url(GITHUB_SRML)).pack(side=tk.LEFT)

        # Step 4: Converted Mods (optional)
        step4 = ttk.LabelFrame(f, text="4️⃣ Mods convertidos (opcional - carpeta *_Android del conversor)", padding=10)
        step4.pack(fill=tk.X, pady=(0, 10))

        self.patch_mods_var = tk.StringVar()
        ttk.Entry(step4, textvariable=self.patch_mods_var, font=("Segoe UI", 10)).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        ttk.Button(step4, text="Seleccionar carpeta",
                   command=lambda: self.select_folder(self.patch_mods_var)).pack(side=tk.LEFT)

        # Step 5: Output APK
        step5 = ttk.LabelFrame(f, text="5️⃣ APK de salida", padding=10)
        step5.pack(fill=tk.X, pady=(0, 15))

        self.patch_out_var = tk.StringVar(value=str(Path.home() / "Desktop" / "SlimeRancher_Modded.apk"))
        ttk.Entry(step5, textvariable=self.patch_out_var, font=("Segoe UI", 10)).pack(
            side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        ttk.Button(step5, text="Guardar como...",
                   command=lambda: self.select_save_file(self.patch_out_var, "APK modificado", [("APK", "*.apk")])).pack(side=tk.LEFT)

        # Action buttons
        btn_frame = ttk.Frame(f)
        btn_frame.pack(fill=tk.X, pady=(10, 0))

        self.patch_prepare_btn = ttk.Button(btn_frame, text="🔧 Preparar herramientas (apktool, signer, keystore)",
                                            command=self.prepare_patcher_tools)
        self.patch_prepare_btn.pack(side=tk.LEFT, padx=(0, 10), ipady=5)

        self.patch_run_btn = ttk.Button(btn_frame, text="🚀 PARCHEAR APK COMPLETO",
                                        command=self.start_apk_patching, style="Accent.TButton")
        self.patch_run_btn.pack(side=tk.LEFT, ipady=5)

        # Progress
        self.patch_progress = ttk.Progressbar(f, mode='indeterminate')
        self.patch_progress.pack(fill=tk.X, pady=(10, 0))

        # Java status
        self.java_status_var = tk.StringVar()
        self.update_java_status()
        ttk.Label(f, textvariable=self.java_status_var, font=("Segoe UI", 9),
                  foreground="green" if self.java_cmd else "red").pack(anchor=tk.W, pady=(10, 0))

    def update_java_status(self):
        self.java_cmd = find_java()
        if self.java_cmd:
            self.java_status_var.set(f"✅ Java detectado: {self.java_cmd}")
        else:
            self.java_status_var.set("❌ Java NO encontrado - Instala JDK 8+ y asegúrate que 'java' esté en PATH")

    def setup_log_tab(self):
        f = self.tab_log

        # Toolbar
        toolbar = ttk.Frame(f)
        toolbar.pack(fill=tk.X, pady=(0, 5))
        ttk.Button(toolbar, text="🗑️ Limpiar", command=self.clear_log).pack(side=tk.LEFT)
        ttk.Button(toolbar, text="💾 Guardar log", command=self.save_log).pack(side=tk.LEFT, padx=(5, 0))
        ttk.Button(toolbar, text="📂 Abrir carpeta trabajo",
                   command=lambda: os.startfile(self.work_dir) if sys.platform == "win32" else None).pack(side=tk.LEFT, padx=(5, 0))

        # Log text
        self.log_text = scrolledtext.ScrolledText(f, font=("Consolas", 9), height=30)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log_text.config(state=tk.DISABLED)

        # Initial log
        self.log(f"{APP_NAME} v{APP_VERSION} iniciado")
        self.log(f"Directorio de trabajo: {self.work_dir}")
        if not self.java_cmd:
            self.log("⚠️ Java no detectado - necesario para APK Patcher", "WARN")

    # ─── UI Helpers ─────────────────────────────────────────────────────────

    def select_file(self, var: tk.StringVar, filetypes: List[tuple]):
        path = filedialog.askopenfilename(filetypes=filetypes)
        if path: var.set(path)

    def select_folder(self, var: tk.StringVar):
        path = filedialog.askdirectory()
        if path: var.set(path)

    def select_save_file(self, var: tk.StringVar, title: str, filetypes: List[tuple]):
        path = filedialog.asksaveasfilename(title=title, filetypes=filetypes, defaultextension=filetypes[0][1])
        if path: var.set(path)

    def open_url(self, url: str):
        import webbrowser
        webbrowser.open(url)

    def log(self, msg: str, level: str = "INFO"):
        log_queue.put(msg, level)

    def poll_log_queue(self):
        msgs = log_queue.get_all()
        if msgs:
            self.log_text.config(state=tk.NORMAL)
            for m in msgs:
                self.log_text.insert(tk.END, m + "\n")
            self.log_text.see(tk.END)
            self.log_text.config(state=tk.DISABLED)
        self.root.after(100, self.poll_log_queue)

    def clear_log(self):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)

    def save_log(self):
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Texto", "*.txt")])
        if path:
            Path(path).write_text(self.log_text.get(1.0, tk.END), encoding='utf-8')
            self.log(f"Log guardado en: {path}")

    def set_status(self, msg: str):
        self.status_var.set(msg)
        self.root.update_idletasks()

    def on_close(self):
        if self.current_thread and self.current_thread.is_alive():
            if not messagebox.askokcancel("Salir", "Hay una operación en curso. ¿Salir anyway?"):
                return
        try: shutil.rmtree(self.work_dir)
        except: pass
        self.root.destroy()

    # ─── Converter Thread ───────────────────────────────────────────────────

    def start_conversion(self):
        inp = self.conv_input_var.get().strip()
        out = self.conv_output_var.get().strip()
        if not inp or not Path(inp).exists():
            messagebox.showerror("Error", "Selecciona un mod de entrada válido")
            return

        self.conv_btn.config(state=tk.DISABLED, text="⏳ Convirtiendo...")
        self.conv_progress.start(10)
        self.set_status("Convirtiendo mod...")
        self.notebook.select(self.tab_log)

        self.current_thread = threading.Thread(target=self.run_conversion, args=(inp, out), daemon=True)
        self.current_thread.start()

    def run_conversion(self, inp: str, out: str):
        try:
            success = self.converter.convert(Path(inp), Path(out))
            self.root.after(0, lambda: self.conversion_finished(success, out))
        except Exception as e:
            self.root.after(0, lambda: self.conversion_finished(False, str(e)))

    def conversion_finished(self, success: bool, out: str):
        self.conv_progress.stop()
        self.conv_btn.config(state=tk.NORMAL, text="🚀 CONVERTIR MOD")
        if success:
            self.set_status("✅ Conversión completada")
            messagebox.showinfo("Éxito", f"Mod convertido:\n{out}\n\nSigue INSTALACION_ANDROID.md")
        else:
            self.set_status("❌ Error en conversión")
            messagebox.showerror("Error", "Revisa el registro para detalles")

    # ─── APK Patcher Threads ────────────────────────────────────────────────

    def prepare_patcher_tools(self):
        if not self.java_cmd:
            messagebox.showerror("Error", "Java no encontrado. Instala JDK 8+ y reinicia la app.")
            return

        self.patch_prepare_btn.config(state=tk.DISABLED, text="⏳ Preparando...")
        self.patch_progress.start(10)
        self.set_status("Descargando herramientas...")
        self.notebook.select(self.tab_log)

        self.patcher = APKPatcher(self.work_dir)
        thread = threading.Thread(target=self.run_prepare_tools, daemon=True)
        thread.start()

    def run_prepare_tools(self):
        success = self.patcher.ensure_tools()
        self.root.after(0, lambda: self.prepare_finished(success))

    def prepare_finished(self, success: bool):
        self.patch_progress.stop()
        self.patch_prepare_btn.config(state=tk.NORMAL, text="🔧 Preparar herramientas")
        if success:
            self.set_status("✅ Herramientas listas")
            messagebox.showinfo("Listo", "apktool, uber-apk-signer y keystore preparados")
        else:
            self.set_status("❌ Error preparando herramientas")
            messagebox.showerror("Error", "Revisa el log (¿Java/JDK instalado?)")

    def start_apk_patching(self):
        # Validate inputs
        apk = self.patch_apk_var.get().strip()
        ml = self.patch_ml_var.get().strip()
        srml = self.patch_srml_var.get().strip()
        out = self.patch_out_var.get().strip()
        mods = self.patch_mods_var.get().strip() or None

        if not all([apk, ml, srml, out]):
            messagebox.showerror("Error", "Completa: APK, MelonLoader ZIP, SRML.dll, APK salida")
            return

        if not Path(apk).exists():
            messagebox.showerror("Error", "APK original no existe")
            return
        if not Path(ml).exists():
            messagebox.showerror("Error", "MelonLoader ZIP no existe")
            return
        if not Path(srml).exists():
            messagebox.showerror("Error", "SRML.dll no existe")
            return
        if mods and not Path(mods).exists():
            messagebox.showerror("Error", "Carpeta de mods no existe")
            return

        if not self.java_cmd:
            messagebox.showerror("Error", "Java no detectado. Click 'Preparar herramientas' primero.")
            return

        self.patch_run_btn.config(state=tk.DISABLED, text="⏳ Parcheando...")
        self.patch_progress.start(10)
        self.set_status("Iniciando parcheo APK...")
        self.notebook.select(self.tab_log)

        if not self.patcher:
            self.patcher = APKPatcher(self.work_dir)

        self.current_thread = threading.Thread(
            target=self.run_apk_patching, args=(apk, ml, srml, mods, out), daemon=True
        )
        self.current_thread.start()

    def run_apk_patching(self, apk: str, ml: str, srml: str, mods: Optional[str], out: str):
        try:
            apk_path = Path(apk)
            ml_path = Path(ml)
            srml_path = Path(srml)
            out_path = Path(out)
            mods_path = Path(mods) if mods else None

            # Step 1: Decompile
            self.log("=== PASO 1: Desempaquetando APK ===")
            decompiled = self.work_dir / "apk_decompiled"
            if not self.patcher.decompile_apk(apk_path, decompiled):
                raise Exception("Falló desempaquetado")

            # Step 2: Inject MelonLoader
            self.log("=== PASO 2: Inyectando MelonLoader ===")
            self.log("⚠️ NOTA: Inyección real de MelonLoader Android requiere parcheo nativo")
            self.log("   Esta versión copia archivos; es posible que necesites parcheo manual de libil2cpp.so")
            self.patcher.inject_melonloader(decompiled, ml_path)

            # Step 3: Inject SRML
            self.log("=== PASO 3: Inyectando SRML ===")
            if not self.patcher.inject_srml(decompiled, srml_path):
                raise Exception("Falló inyección SRML")

            # Step 4: Inject mods
            if mods_path:
                self.log("=== PASO 4: Inyectando mods convertidos ===")
                self.patcher.inject_mods(decompiled, mods_path / "Mods")

            # Step 5: Recompile
            self.log("=== PASO 5: Reempaquetando APK ===")
            unsigned_apk = self.work_dir / "unsigned.apk"
            if not self.patcher.recompile_apk(decompiled, unsigned_apk):
                raise Exception("Falló reempaquetado")

            # Step 6: Sign
            self.log("=== PASO 6: Firmando APK ===")
            if not self.patcher.sign_apk(unsigned_apk):
                raise Exception("Falló firma (¿keystore OK?)")

            # Step 7: Copy to output
            shutil.copy2(unsigned_apk, out_path)

            self.root.after(0, lambda: self.patching_finished(True, str(out_path)))

        except Exception as e:
            self.root.after(0, lambda: self.patching_finished(False, str(e)))

    def patching_finished(self, success: bool, msg: str):
        self.patch_progress.stop()
        self.patch_run_btn.config(state=tk.NORMAL, text="🚀 PARCHEAR APK COMPLETO")
        if success:
            self.set_status(f"✅ APK parcheado: {msg}")
            messagebox.showinfo("¡Éxito!", f"APK modificado creado:\n{msg}\n\n"
                           "⚠️ PRUEBA EN EMULADOR PRIMERO (VMOS, F1 VM, etc.)\n"
                           "La inyección de MelonLoader Android es EXPERIMENTAL.")
        else:
            self.set_status(f"❌ Error: {msg}")
            messagebox.showerror("Error", f"Falló el parcheo:\n{msg}\n\nRevisa el registro.")

# ─── Entry Point ────────────────────────────────────────────────────────────

def main():
    root = tk.Tk()
    # Windows: try to set DPI awareness
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except:
        pass

    app = SlimeRancherToolkit(root)
    root.mainloop()

if __name__ == "__main__":
    main()
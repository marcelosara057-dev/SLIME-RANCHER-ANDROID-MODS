# Slime Rancher Mod Toolkit

**Todo-en-uno:** Conversor de mods PC→Android + Asistente para inyectar MelonLoader+SRML en APK

## 🎯 Qué hace

| Pestaña | Función |
|---------|---------|
| **📦 Conversor de Mods** | Convierte mods de PC (.zip/.rar/carpeta con .dll + assets) → estructura `Mods/` + `UserData/Mods/` lista para Android con MelonLoader+SRML |
| **🔧 Asistente APK** | Te guía paso a paso para: desempaquetar APK original → inyectar MelonLoader Android + SRML + tus mods → reempaquetar → firmar → APK modificado listo para instalar |

---

## 🚀 Uso rápido (Windows)

### Opción A: Usar el .exe ya compilado (recomendado)
1. Descarga `SlimeRancherModToolkit.exe` (ver sección "Compilar" abajo)
2. Ejecútalo — **no necesita Python ni Java instalados** (Java solo para pestaña APK)
3. Usa las dos pestañas según necesites

### Opción B: Ejecutar desde código (requiere Python)
```cmd
# Instalar dependencias
pip install patoolib pyunpack pillow

# Ejecutar
python app_main.py
```

---

## 📦 Pestaña 1: Conversor de Mods

### Entrada
- Archivo: `.zip`, `.rar`, `.7z`, `.tar.gz`, `.tgz`, `.tar`
- Carpeta: Directorio con `ModName.dll`, `manifest.json` (opcional), `assets/`

### Salida
```
ModName_Android/
├── Mods/
│   └── ModName.dll          ← Copia a: /Android/data/.../files/Mods/
├── UserData/
│   └── Mods/
│       └── ModName/         ← Copia a: /Android/data/.../files/UserData/
│           ├── assets/...
│           └── config.json
├── manifest.json            ← Info del mod + instrucciones
└── INSTALACION_ANDROID.md   ← Guía paso a paso
```

### Requisitos en Android
- Puerto de Slime Rancher con **MelonLoader** instalado
- **SRML.dll** en la carpeta `Mods/`

---

## 🔧 Pestaña 2: Asistente APK (Experimental)

> ⚠️ **ADVERTENCIA:** Esta función modifica el APK original. Úsalo BAJO TU PROPIO RIESGO.
> - Haz **backup de tu APK original**
> - Prueba **primero en emulador** (VMOS Pro, F1 VM, LDPlayer)
> - MelonLoader Android parchea código nativo (`libil2cpp.so`) — puede fallar según versión

### Qué necesitas preparar

| Archivo | Dónde conseguirlo |
|---------|-------------------|
| **APK original** | Tu copia legal de Slime Rancher Android |
| **MelonLoader Android (ZIP)** | [GitHub Releases](https://github.com/LavaGang/MelonLoader/releases) — busca versión Android |
| **SRML.dll** | [GitHub Releases](https://github.com/fiftypoints/SRML/releases) |
| **Mods convertidos** | Opcional: carpeta `*_Android` de la pestaña 1 |

### Pasos en la app

1. **Preparar herramientas** → Descarga `apktool`, `uber-apk-signer`, genera keystore debug
2. **Seleccionar archivos** → APK original, MelonLoader ZIP, SRML.dll, mods (opcional), APK salida
3. **PARCHEAR APK COMPLETO** → La app ejecuta:
   - `apktool d` (desempaquetar)
   - Inyecta MelonLoader (copia archivos — **parcheo nativo es manual**)
   - Inyecta SRML.dll en `assets/bin/Data/Managed/Mods/`
   - Inyecta tus mods en misma carpeta
   - `apktool b` (reempaquetar)
   - `uber-apk-signer` (firmar con keystore debug)
4. **Resultado**: `SlimeRancher_Modded.apk` listo para instalar

### Requisitos en el PC donde EJECUTES el .exe
- **Java JDK 8+** instalado y en PATH (`java -version` debe funcionar)
- Windows 10/11 (probado)

---

## 🛠 Compilar el .exe tú mismo

### Requisitos previos
1. **Python 3.8+** de [python.org](https://python.org/downloads/) ✅ **Marca "Add Python to PATH"**
2. **NO uses** la versión de Microsoft Store (no permite compilar)

### Pasos
```cmd
# 1. Abre CMD en la carpeta del proyecto
cd ruta\a\sr_mod_converter

# 2. Instala herramientas de build
pip install pyinstaller pillow

# 3. Compila (tarda 1-3 min)
build_toolkit.bat
```

### Resultado
```
dist/SlimeRancherModToolkit.exe   (~30-40 MB)
```

**Este .exe funciona en cualquier Windows SIN Python instalado.**

---

## 📋 Estructura del proyecto

```
sr_mod_converter/
├── app_main.py              # ← App principal (2 pestañas + log)
├── build_toolkit.bat        # ← Script de compilación Windows
├── converter.py             # Lógica conversor (CLI standalone)
├── gui_converter.py         # GUI antigua (solo conversor)
├── run_converter.bat        # Launcher CLI antiguo
├── run_gui.bat              # Launcher GUI antiguo
├── create_icon.py           # Genera icono .ico
├── requirements.txt         # patoolib, pyunpack, pillow
├── README.md                # Este archivo
├── test_mod/                # Mod de prueba
│   ├── ExampleMod.dll
│   ├── manifest.json
│   └── assets/...
└── dist/                    # Se crea al compilar
    └── SlimeRancherModToolkit.exe
```

---

## ❓ Solución de problemas

| Problema | Solución |
|----------|----------|
| "Python not found" al compilar | Instala Python de python.org, marca "Add to PATH", reinicia CMD |
| "Java not found" en pestaña APK | Instala JDK 8+ (Oracle/OpenJDK), asegúrate que `java -version` funciona |
| Error "access denied" firmando APK | Ejecuta CMD como Administrador, o usa keystore propio |
| MelonLoader no carga en Android | La inyección nativa es compleja; busca "MelonLoader Android Slime Rancher" en GitHub/Discord para parches específicos de tu versión |
| Mod no funciona en Android | Verifica: misma versión Unity, sin código nativo (C++), SRML cargado antes |

---

## 🔗 Recursos útiles

- **MelonLoader Android**: https://github.com/LavaGang/MelonLoader
- **SRML**: https://github.com/fiftypoints/SRML
- **apktool**: https://github.com/iBotPeaches/Apktool
- **uber-apk-signer**: https://github.com/patrickfav/uber-apk-signer
- **Comunidad Slime Rancher Modding**: Discord / NexusMods / GameBanana

---

## ⚖️ Legal

- Esta herramienta es para **uso personal y educativo**
- Modificar APKs de apps de Google Play puede violar ToS
- No redistribuyas APKs modificados
- Apoya a los desarrolladores comprando el juego oficial

---

## 📄 Licencia

MIT License — Úsalo, modifícalo, compártelo libremente.
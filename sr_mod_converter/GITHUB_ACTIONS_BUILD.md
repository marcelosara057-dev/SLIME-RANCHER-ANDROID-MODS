# Compilar .exe gratis en la nube con GitHub Actions

## 🎯 Objetivo
Obtener `SlimeRancherModToolkit.exe` **sin instalar Python ni nada en tu PC**.

---

## 📋 Pasos (5 minutos, gratis)

### 1. Crea cuenta en GitHub (si no tienes)
→ https://github.com/signup

### 2. Crea un repositorio nuevo
- Botón **"New repository"** (esquina sup. der. +)
- Nombre: `sr-mod-toolkit` (o como quieras)
- **Público** (gratis ilimitado) o Privado
- ✅ "Add a README file"
- **Create repository**

### 3. Sube los archivos
**Opción A: Arrastrar y soltar (web)**
- En tu repo → **"Add file"** → **"Upload files"**
- Arrastra **TODA la carpeta `sr_mod_converter`** (con su contenido)
- Commit changes

**Opción B: GitHub Desktop (más fácil para carpetas)**
- Descarga GitHub Desktop → Clona tu repo → Copia carpeta `sr_mod_converter` dentro → Commit + Push

### 4. Ejecuta el workflow
- En tu repo → Pestaña **"Actions"**
- Verás **"Build SlimeRancherModToolkit .exe"** en la barra lateral izquierda
- Click en ese workflow
- Botón **"Run workflow"** (derecha) → **"Run workflow"** (verde)
- Espera 2-4 minutos (verás log en vivo)

### 5. Descarga el .exe
- Cuando termine (check verde ✅)
- Click en el job **"Build Windows .exe"**
- Abajo en **"Artifacts"** → Click **"SlimeRancherModToolkit-Windows"**
- Se baja un `.zip` → Descomprime → **`SlimeRancherModToolkit.exe`**

---

## 🎁 Bonus: Releases automáticas

Si quieres que cada versión tenga su .exe en la página de Releases:

1. Crea un **tag** (versión):
```cmd
# En tu PC local (si tienes git):
git tag v1.0.0
git push origin v1.0.0
```

2. O desde la web:
- Repo → **"Releases"** (derecha) → **"Create a new release"**
- Tag: `v1.0.0` → Title: `v1.0.0` → **Publish release**

3. El workflow detecta el tag y **sube el .exe automáticamente a la release**

---

## 🔧 Si algo falla

| Error | Solución |
|-------|----------|
| "Python not found" | El workflow ya instala Python 3.11 — no toques nada |
| "PyInstaller failed" | Revisa logs en Actions → busca líneas rojas |
| "No artifact" | El build falló antes — revisa step "Build executable" |
| Timeout (>15 min) | Raro — vuelve a lanzar "Run workflow" |

---

## 📁 Estructura que debe quedar en tu repo

```
tu-repo/
├── .github/
│   └── workflows/
│       └── build.yml          ← Este archivo (ya incluido)
└── sr_mod_converter/
    ├── app_main.py
    ├── build_toolkit.bat
    ├── converter.py
    ├── gui_converter.py
    ├── requirements.txt
    ├── README.md
    ├── test_mod/
    └── ... (resto de archivos)
```

---

## ⚡ Alternativa aún más fácil: GitHub Codespaces

Si no quieres ni subir archivos:
1. En tu repo → Botón **"Code"** → **"Codespaces"** → **"Create codespace on main"**
2. Espera a que abra VS Code en el navegador
3. Terminal: `cd sr_mod_converter && pip install pyinstaller pillow && build_toolkit.bat`
4. En el panel izquierdo (Explorer) → `dist/SlimeRancherModToolkit.exe` → Click derecho → **Download**

---

## 🎉 Resultado
Tienes `SlimeRancherModToolkit.exe` **compilado en la nube, gratis, sin instalar nada en tu PC**.

¡Pruébalo y me dices si te funcionó!
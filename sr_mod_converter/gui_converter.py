#!/usr/bin/env python3
"""
Slime Rancher Mod Converter - GUI Version
Interfaz gráfica simple para convertir mods PC -> Android
"""

import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import threading
import sys
import os

# Añadir el directorio actual al path para importar converter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from converter import ModConverter
from pathlib import Path


class ConverterGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Slime Rancher Mod Converter: PC → Android")
        self.root.geometry("700x550")
        self.root.minsize(600, 450)

        self.converter = ModConverter(verbose=True)
        self.setup_ui()

    def setup_ui(self):
        # Frame principal
        main_frame = tk.Frame(self.root, padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Título
        title_label = tk.Label(main_frame,
                               text="🐌 Slime Rancher Mod Converter",
                               font=("Segoe UI", 16, "bold"))
        title_label.pack(pady=(0, 5))

        subtitle_label = tk.Label(main_frame,
                                  text="Convierte mods de PC a formato Android (MelonLoader + SRML)",
                                  font=("Segoe UI", 10),
                                  fg="gray")
        subtitle_label.pack(pady=(0, 20))

        # Sección de entrada
        input_frame = tk.LabelFrame(main_frame, text="📂 Mod de entrada", font=("Segoe UI", 10, "bold"), padx=10, pady=10)
        input_frame.pack(fill=tk.X, pady=(0, 15))

        self.input_var = tk.StringVar()
        input_entry = tk.Entry(input_frame, textvariable=self.input_var, font=("Segoe UI", 10))
        input_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))

        btn_file = tk.Button(input_frame, text="Archivo (ZIP/RAR/7z)",
                             command=self.select_file, width=18)
        btn_file.pack(side=tk.LEFT, padx=(0, 5))

        btn_folder = tk.Button(input_frame, text="Carpeta",
                               command=self.select_folder, width=12)
        btn_folder.pack(side=tk.LEFT)

        # Sección de salida
        output_frame = tk.LabelFrame(main_frame, text="📁 Carpeta de salida", font=("Segoe UI", 10, "bold"), padx=10, pady=10)
        output_frame.pack(fill=tk.X, pady=(0, 15))

        self.output_var = tk.StringVar(value="./converted_mods")
        output_entry = tk.Entry(output_frame, textvariable=self.output_var, font=("Segoe UI", 10))
        output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))

        btn_output = tk.Button(output_frame, text="Examinar...",
                               command=self.select_output, width=12)
        btn_output.pack(side=tk.LEFT)

        # Botón de conversión
        self.convert_btn = tk.Button(main_frame,
                                     text="🚀 CONVERTIR MOD",
                                     font=("Segoe UI", 12, "bold"),
                                     bg="#4CAF50", fg="white",
                                     command=self.start_conversion,
                                     height=2)
        self.convert_btn.pack(fill=tk.X, pady=(10, 15))

        # Barra de progreso / log
        log_frame = tk.LabelFrame(main_frame, text="📋 Registro", font=("Segoe UI", 10, "bold"), padx=10, pady=10)
        log_frame.pack(fill=tk.BOTH, expand=True)

        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, font=("Consolas", 9))
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log_text.config(state=tk.DISABLED)

        # Info inferior
        info_text = ("ℹ️ Requisitos en Android: Puerto con MelonLoader + SRML instalado\n"
                     "   Copiar carpeta 'Mods/' y 'UserData/' a la instalación del juego en Android")
        info_label = tk.Label(main_frame, text=info_text, font=("Segoe UI", 8), fg="gray", justify=tk.LEFT)
        info_label.pack(anchor=tk.W, pady=(10, 0))

    def log(self, message):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.NORMAL)

    def select_file(self):
        filepath = filedialog.askopenfilename(
            title="Seleccionar mod (ZIP, RAR, 7z, TAR.GZ)",
            filetypes=[
                ("Archivos comprimidos", "*.zip *.rar *.7z *.tar.gz *.tgz *.tar"),
                ("Todos los archivos", "*.*")
            ]
        )
        if filepath:
            self.input_var.set(filepath)

    def select_folder(self):
        folderpath = filedialog.askdirectory(title="Seleccionar carpeta del mod")
        if folderpath:
            self.input_var.set(folderpath)

    def select_output(self):
        folderpath = filedialog.askdirectory(title="Seleccionar carpeta de salida")
        if folderpath:
            self.output_var.set(folderpath)

    def start_conversion(self):
        input_path = self.input_var.get().strip()
        output_path = self.output_var.get().strip()

        if not input_path:
            messagebox.showerror("Error", "Selecciona un archivo o carpeta de entrada")
            return

        if not os.path.exists(input_path):
            messagebox.showerror("Error", f"La ruta no existe:\n{input_path}")
            return

        # Deshabilitar botón durante conversión
        self.convert_btn.config(state=tk.DISABLED, text="⏳ Convirtiendo...")
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)

        # Ejecutar en hilo separado
        thread = threading.Thread(target=self.run_conversion, args=(input_path, output_path))
        thread.daemon = True
        thread.start()

    def run_conversion(self, input_path, output_path):
        try:
            # Redirect converter log to GUI
            import io
            import sys
            from contextlib import redirect_stdout, redirect_stderr

            class GUILogger:
                def __init__(self, gui):
                    self.gui = gui
                def write(self, msg):
                    if msg.strip():
                        self.gui.root.after(0, lambda m=msg.strip(): self.gui.log(m))
                def flush(self):
                    pass

            logger = GUILogger(self)

            with redirect_stdout(logger), redirect_stderr(logger):
                success = self.converter.convert(Path(input_path), Path(output_path))

            self.root.after(0, lambda: self.conversion_finished(success, output_path))

        except Exception as e:
            self.root.after(0, lambda: self.conversion_finished(False, str(e)))

    def conversion_finished(self, success, output_path):
        self.convert_btn.config(state=tk.NORMAL, text="🚀 CONVERTIR MOD")

        if success:
            self.log(f"\n✅ ¡Conversión completada!")
            self.log(f"   Salida: {output_path}")
            messagebox.showinfo("Éxito",
                                f"Mod convertido correctamente.\n\n"
                                f"Carpeta de salida: {output_path}\n\n"
                                f"Sigue las instrucciones en INSTALACION_ANDROID.md")
        else:
            self.log(f"\n❌ Error en la conversión")
            messagebox.showerror("Error", "La conversión falló. Revisa el registro para detalles.")


def main():
    root = tk.Tk()
    app = ConverterGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
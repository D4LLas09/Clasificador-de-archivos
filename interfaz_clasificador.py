"""
interfaz_clasificador.py - Interfaz gráfica para el clasificador de archivos.

Uso: python interfaz_clasificador.py
"""
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
import threading

# Importamos la lógica de tu script original
import clasificador_archivos as logica

class AppClasificador(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Organizador de Archivos :D")
        self.geometry("650x500")
        self.minsize(500, 400)
        
        self.carpeta_actual = None
        
        marco = ttk.Frame(self, padding=15)
        marco.pack(fill="both", expand=True)
        
        # --- Sección Superior: Selección de carpeta ---
        frame_top = ttk.LabelFrame(marco, text="1. Selecciona la carpeta", padding=10)
        frame_top.pack(fill="x", pady=(0, 10))
        
        self.lbl_ruta = ttk.Label(frame_top, text="Ninguna carpeta seleccionada", foreground="gray")
        self.lbl_ruta.pack(side="left", fill="x", expand=True)
        
        ttk.Button(frame_top, text="Buscar carpeta...", command=self.elegir_carpeta).pack(side="right")
        
        # --- Sección Central: Acciones ---
        frame_acciones = ttk.LabelFrame(marco, text="2. Acciones", padding=10)
        frame_acciones.pack(fill="x", pady=(0, 10))
        
        # Botones
        self.btn_simular = ttk.Button(frame_acciones, text="🔍 Simular (ver qué haría)", command=self.simular, state="disabled")
        self.btn_simular.pack(side="left", padx=5)
        
        self.btn_organizar = ttk.Button(frame_acciones, text="📦 Organizar archivos", command=self.organizar, state="disabled")
        self.btn_organizar.pack(side="left", padx=5)
        
        self.btn_deshacer = ttk.Button(frame_acciones, text="↩️ Deshacer última", command=self.deshacer, state="disabled")
        self.btn_deshacer.pack(side="left", padx=5)
        
        # --- Sección Inferior: Consola de salida ---
        frame_log = ttk.LabelFrame(marco, text="Registro de actividad", padding=10)
        frame_log.pack(fill="both", expand=True)
        
        self.texto_log = tk.Text(frame_log, state="disabled", bg="#1e1e1e", fg="#d4d4d4", font=("Consolas", 9))
        self.texto_log.pack(fill="both", expand=True)
        
        # Etiquetas de color para el log
        self.texto_log.tag_configure("ok", foreground="#4ec9b0")
        self.texto_log.tag_configure("error", foreground="#f48771")
        self.texto_log.tag_configure("info", foreground="#569cd6")

    def log(self, mensaje, tag="info"):
        self.texto_log.config(state="normal")
        self.texto_log.insert("end", mensaje + "\n", tag)
        self.texto_log.see("end")
        self.texto_log.config(state="disabled")

    def elegir_carpeta(self):
        ruta = filedialog.askdirectory(title="Elige la carpeta a organizar")
        if not ruta:
            return
            
        carpeta = Path(ruta)
        if logica.carpeta_peligrosa(carpeta):
            messagebox.showerror("Carpeta no permitida", "Por seguridad no se organizan carpetas del sistema ni unidades raíz.")
            return
            
        self.carpeta_actual = carpeta
        self.lbl_ruta.config(text=str(carpeta), foreground="black")
        self.btn_simular.config(state="normal")
        self.btn_organizar.config(state="normal")
        self.btn_deshacer.config(state="normal")
        
        self.texto_log.config(state="normal")
        self.texto_log.delete("1.0", "end")
        self.texto_log.config(state="disabled")
        self.log(f"Carpeta seleccionada: {carpeta}")

    def simular(self):
        if not self.carpeta_actual: return
        self.log("\n--- MODO SIMULACIÓN ---", "ok")
        
        # Usamos la lógica de tu script pero capturando la salida
        pendientes = logica.organizar(self.carpeta_actual, simulacion=True, verbose=False)
        
        if not pendientes:
            self.log("No hay archivos para organizar.", "info")
            return
            
        self.log(f"Se moverían {len(pendientes)} archivo(s):", "info")
        for mov in pendientes:
            origen = Path(mov["origen"]).name
            destino = Path(mov["destino"]).parent.name + "/" + Path(mov["destino"]).name
            self.log(f"  {origen}  ->  {destino}", "info")

    def organizar(self):
        if not self.carpeta_actual: return
        
        # Primero simulamos para saber cuántos son
        pendientes = logica.organizar(self.carpeta_actual, simulacion=True, verbose=False)
        if not pendientes:
            messagebox.showinfo("Nada que hacer", "No hay archivos para organizar en esa carpeta.")
            return
            
        if not messagebox.askyesno("Confirmar", f"Se moverán {len(pendientes)} archivo(s). ¿Continuar?"):
            return
            
        self.log("\n--- ORGANIZANDO ---", "ok")
        self.btn_organizar.config(state="disabled")
        
        # Ejecutamos en un hilo para que la ventana no se congele
        threading.Thread(target=self._tarea_organizar, daemon=True).start()

    def _tarea_organizar(self):
        movidos = logica.organizar(self.carpeta_actual, simulacion=False, verbose=False)
        # Volvemos al hilo principal para actualizar la interfaz
        self.after(0, self._fin_organizar, len(movidos))

    def _fin_organizar(self, cantidad):
        self.btn_organizar.config(state="normal")
        self.log(f"¡Listo! Se organizaron {cantidad} archivo(s) correctamente.", "ok")
        messagebox.showinfo("Listo", f"Se organizaron {cantidad} archivo(s).")

    def deshacer(self):
        if not self.carpeta_actual: return
        self.log("\n--- DESHACIENDO ---", "ok")
        n = logica.deshacer(self.carpeta_actual, verbose=False)
        if n > 0:
            self.log(f"Se restauraron {n} archivo(s) a su ubicación original.", "ok")
            messagebox.showinfo("Deshecho", f"Se restauraron {n} archivo(s).")
        else:
            self.log("No había nada que deshacer (o el log no existe).", "error")
            messagebox.showinfo("Nada que deshacer", "No se encontraron movimientos recientes.")

if __name__ == "__main__":
    AppClasificador().mainloop()

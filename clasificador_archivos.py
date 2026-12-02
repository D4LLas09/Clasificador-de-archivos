#!/usr/bin/env python3
"""
Clasificador de archivos: organiza los archivos de una carpeta en subcarpetas
según su extensión (Imagenes, Documentos, Videos, etc.).

Uso:
  python clasificador_archivos.py                    -> abre ventanas para elegir carpeta
  python clasificador_archivos.py C:\\Users\\yo\\Descargas
  python clasificador_archivos.py CARPETA --simular  -> muestra qué haría, sin mover nada
  python clasificador_archivos.py CARPETA --deshacer -> revierte la última organización
  python clasificador_archivos.py CARPETA --vigilar  -> organiza continuamente (Ctrl+C para salir)

Seguridad: solo procesa los archivos del nivel superior de la carpeta, nunca
sobrescribe (renombra "archivo (1).ext" si hay conflicto) y guarda un registro
para poder deshacer.
"""
import argparse
import json
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

LOG_NAME = ".organizador_log.json"
TEMPORALES = {".crdownload", ".part", ".tmp", ".download", ".partial"}
IGNORAR_NOMBRES = {"desktop.ini", "thumbs.db"}
PROHIBIDAS = {"windows", "program files", "program files (x86)", "system32", "programdata"}

CATEGORIAS = {
    "Imagenes": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg", ".tiff", ".ico", ".heic"},
    "Documentos": {".pdf", ".doc", ".docx", ".txt", ".odt", ".rtf", ".md", ".epub"},
    "Hojas_de_calculo": {".xls", ".xlsx", ".csv", ".ods"},
    "Presentaciones": {".ppt", ".pptx", ".odp"},
    "Videos": {".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm"},
    "Audio": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a"},
    "Comprimidos": {".zip", ".rar", ".7z", ".tar", ".gz", ".bz2"},
    "Programas": {".exe", ".msi", ".apk"},
    "Codigo": {".py", ".js", ".ts", ".html", ".css", ".java", ".c", ".cpp", ".cs", ".json",
               ".xml", ".sql", ".ps1", ".bat", ".sh", ".php"},
    "Imagenes_de_disco": {".iso", ".img", ".vhd", ".vmdk"},
}
EXT_A_CATEGORIA = {ext: cat for cat, exts in CATEGORIAS.items() for ext in exts}
OTROS = "Otros"


def categoria_de(archivo: Path) -> str:
    return EXT_A_CATEGORIA.get(archivo.suffix.lower(), OTROS)


def carpeta_peligrosa(carpeta: Path) -> bool:
    return carpeta.parent == carpeta or any(p.lower() in PROHIBIDAS for p in carpeta.parts)


def listar_archivos(carpeta: Path, min_edad: float = 0):
    propio = Path(__file__).resolve()
    ahora = time.time()
    for p in sorted(carpeta.iterdir()):
        if not p.is_file() or p.name.startswith(".") or p.name.lower() in IGNORAR_NOMBRES:
            continue
        if p.suffix.lower() in TEMPORALES or p.resolve() == propio:
            continue
        if min_edad and ahora - p.stat().st_mtime < min_edad:
            continue  # probablemente aún se está escribiendo/descargando
        yield p


def destino_unico(destino: Path) -> Path:
    if not destino.exists():
        return destino
    n = 1
    while True:
        cand = destino.with_name(f"{destino.stem} ({n}){destino.suffix}")
        if not cand.exists():
            return cand
        n += 1


def guardar_log(carpeta: Path, movimientos: list):
    ruta = carpeta / LOG_NAME
    try:
        historial = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else []
    except ValueError:
        historial = []
    historial.append({"fecha": datetime.now().isoformat(timespec="seconds"), "movimientos": movimientos})
    ruta.write_text(json.dumps(historial, ensure_ascii=False, indent=2), encoding="utf-8")


def organizar(carpeta: Path, simulacion=False, verbose=True, min_edad=0) -> list:
    movimientos = []
    for archivo in listar_archivos(carpeta, min_edad):
        dir_dest = carpeta / categoria_de(archivo)
        destino = destino_unico(dir_dest / archivo.name)
        if not simulacion:
            try:
                dir_dest.mkdir(exist_ok=True)
                shutil.move(str(archivo), str(destino))
            except OSError as e:
                if verbose:
                    print(f"  ! No se pudo mover {archivo.name}: {e}")
                continue
        if verbose:
            print(f"  {'[simulado] ' if simulacion else ''}{archivo.name}  ->  {dir_dest.name}/{destino.name}")
        movimientos.append({"origen": str(archivo), "destino": str(destino)})
    if movimientos and not simulacion:
        guardar_log(carpeta, movimientos)
    return movimientos


def deshacer(carpeta: Path, verbose=True) -> int:
    ruta = carpeta / LOG_NAME
    try:
        historial = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        historial = []
    if not historial:
        if verbose:
            print("No hay nada que deshacer.")
        return 0
    ultimo = historial.pop()
    n = 0
    for m in reversed(ultimo["movimientos"]):
        dest, orig = Path(m["destino"]), Path(m["origen"])
        if not dest.exists():
            continue
        try:
            shutil.move(str(dest), str(destino_unico(orig)))
            n += 1
        except OSError as e:
            if verbose:
                print(f"  ! No se pudo restaurar {dest.name}: {e}")
    for cat in list(CATEGORIAS) + [OTROS]:  # limpia carpetas que quedaron vacías
        d = carpeta / cat
        if d.is_dir() and not any(d.iterdir()):
            d.rmdir()
    ruta.write_text(json.dumps(historial, ensure_ascii=False, indent=2), encoding="utf-8")
    if verbose:
        print(f"Restaurados {n} archivo(s) a su ubicación original.")
    return n


def vigilar(carpeta: Path, intervalo: int = 5):
    print(f"Vigilando '{carpeta}' cada {intervalo} s. Ctrl+C para detener.")
    try:
        while True:
            organizar(carpeta, min_edad=3)
            time.sleep(intervalo)
    except KeyboardInterrupt:
        print("\nDetenido.")


def modo_grafico():
    import tkinter as tk
    from tkinter import filedialog, messagebox
    raiz = tk.Tk()
    raiz.withdraw()
    elegida = filedialog.askdirectory(title="Elige la carpeta a organizar")
    if not elegida:
        return
    carpeta = Path(elegida)
    if carpeta_peligrosa(carpeta):
        messagebox.showerror("Carpeta no permitida", "Por seguridad no se organizan carpetas del sistema ni unidades raíz.")
        return
    r = messagebox.askyesnocancel(
        "Clasificador de archivos",
        f"Carpeta: {carpeta}\n\nSí = organizar por extensión\nNo = deshacer la última organización\nCancelar = salir")
    if r is None:
        return
    if r is False:
        n = deshacer(carpeta, verbose=False)
        messagebox.showinfo("Listo", f"Se restauraron {n} archivo(s).")
        return
    pendientes = organizar(carpeta, simulacion=True, verbose=False)
    if not pendientes:
        messagebox.showinfo("Nada que hacer", "No hay archivos para organizar en esa carpeta.")
        return
    if messagebox.askyesno("Confirmar", f"Se moverán {len(pendientes)} archivo(s) a subcarpetas. ¿Continuar?"):
        movidos = organizar(carpeta, verbose=False)
        messagebox.showinfo("Listo", f"Se organizaron {len(movidos)} archivo(s).")


def main():
    ap = argparse.ArgumentParser(description="Organiza archivos de una carpeta según su extensión.")
    ap.add_argument("carpeta", nargs="?", help="Carpeta a organizar (si se omite, se abre un selector)")
    ap.add_argument("--simular", action="store_true", help="Muestra qué se haría sin mover nada")
    ap.add_argument("--deshacer", action="store_true", help="Revierte la última organización")
    ap.add_argument("--vigilar", action="store_true", help="Organiza de forma continua")
    ap.add_argument("--intervalo", type=int, default=5, help="Segundos entre revisiones con --vigilar")
    args = ap.parse_args()

    if not args.carpeta:
        return modo_grafico()
    carpeta = Path(args.carpeta).expanduser().resolve()
    if not carpeta.is_dir():
        sys.exit(f"La carpeta no existe: {carpeta}")
    if carpeta_peligrosa(carpeta):
        sys.exit("Por seguridad no se organizan carpetas del sistema ni unidades raíz.")

    if args.deshacer:
        deshacer(carpeta)
    elif args.vigilar:
        vigilar(carpeta, args.intervalo)
    else:
        movs = organizar(carpeta, simulacion=args.simular)
        print(f"\n{len(movs)} archivo(s) {'se moverían' if args.simular else 'movidos'}.")


if __name__ == "__main__":
    main()

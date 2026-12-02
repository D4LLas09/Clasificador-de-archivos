# Clasificador de Archivos 

Herramienta de escritorio (Python + Tkinter) que organiza automáticamente los archivos de una carpeta en subcarpetas según su extensión: Imágenes, Documentos, Videos, Música, Código, Comprimidos, etc.

Incluye **interfaz gráfica**, **modo consola (CLI)**, **modo simulación** para previsualizar cambios, **vigilancia continua** de carpetas y opción para **deshacer** la última organización.

>  **Seguro por diseño:** no sobrescribe archivos existentes, no toca carpetas del sistema y guarda un registro para poder revertir los cambios.

## Características

-  **Interfaz gráfica** amigable con Tkinter (seleccionar carpeta, simular, organizar, deshacer).
-  **Modo CLI** con argumentos para automatizar tareas.
-  **Modo simulación**: muestra qué haría sin mover nada.
-  **Modo vigilancia**: organiza continuamente los archivos nuevos (ideal para la carpeta de Descargas).
-  **Deshacer**: revierte la última organización gracias a un log en JSON.
-  **Protecciones**:
  - No mueve archivos en uso o descargas incompletas (`.crdownload`, `.part`, etc.).
  - Evita carpetas del sistema (`Windows`, `Program Files`, `System32`…).
  - Si existe un archivo con el mismo nombre, lo renombra como `archivo (1).ext`.

## Cómo usarlo

### Requisitos
- Python 3.8 o superior.
- No requiere paquetes externos (solo biblioteca estándar).

### Interfaz gráfica
```bash
python interfaz_clasificador.py

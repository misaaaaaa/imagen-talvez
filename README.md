# una imagen, tal vez

Trabajo para el curso de Cynthia Shuffer **"una imagen, tal vez. genealogías críticas fuera de norma"**, en el Doctorado en Artes y Humanidades.

Sitio: <https://misaaaaaa.github.io/imagen-talvez/>

## Secciones

### Constelación

[constelacion.html](https://misaaaaaa.github.io/imagen-talvez/constelacion.html) · fuente: [constelacion.md](./constelacion.md)

Las fuentes citadas están en [bibliografia.md](./bibliografia.md).

### Mosaico

[index.html](https://misaaaaaa.github.io/imagen-talvez/) · también [todas.html](https://misaaaaaa.github.io/imagen-talvez/todas.html)

### Bitácora

[bitacora.html](https://misaaaaaa.github.io/imagen-talvez/bitacora.html) · fuente: [bitacora.md](./bitacora.md)

El registro del curso, encargo por encargo: el problema de investigación (el sonido, la naturaleza, la emergencia), la elección de la imagen, las primeras asociaciones, las reuniones y los avances hasta llegar a la constelación.

## Cómo está hecho

Todo el contenido se escribe en Markdown y las páginas lo leen o se regeneran a partir de él.

| Archivo | Qué contiene |
| --- | --- |
| [constelacion.md](./constelacion.md) | Conexiones (`- a -> b : palabra`), un `## nombre` por imagen con su texto, y las posiciones guardadas desde el editor |
| [imagenes.md](./imagenes.md) | Catálogo de imágenes: archivo, descripción, tags y fecha |
| [tags.md](./tags.md) | Vocabulario de tags |
| [bitacora.md](./bitacora.md) | Texto de la bitácora |
| [bibliografia.md](./bibliografia.md) | Textos citados, e imágenes e ilustraciones aparte |
| [constelaciones/](./constelaciones/) | Constelaciones alternativas (ocultas en el sitio) |
| [imagenes/](./imagenes/), [buscador-magos/](./buscador-magos/) | Archivos de imagen |

### Editar la constelación

```bash
python3 editor.py
```

Abre `http://127.0.0.1:8765/editor.html`, donde se pueden mover los nodos, editar conexiones y tags. Guarda directamente en `constelacion.md`, `imagenes.md` y `tags.md`.

### Actualizar el mosaico

Después de cambiar la constelación o el catálogo:

```bash
python3 grid-update.py
```

El script toma las imágenes que aparecen en [constelacion.md](./constelacion.md) (buscándolas en [imagenes.md](./imagenes.md)), regenera la grilla de [index.html](./index.html) con sus textos, y rehace [todas.html](./todas.html) con todas las imágenes de las carpetas.

En [imagenes.md](./imagenes.md), el texto entre corchetes de `![descripción](./imagenes/archivo.jpg)` es el pie de foto. Para ocultar una imagen sin borrarla, se comenta con `<!-- ... -->`.

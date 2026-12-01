#!/usr/bin/env python3
import html
import json
import os
import random
import re
import subprocess
import unicodedata
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
IMAGES_DIR = BASE_DIR / "imagenes"
INDEX_HTML = BASE_DIR / "index.html"
IMAGES_MD = BASE_DIR / "imagenes.md"

VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".avif", ".svg"}


def parse_images_from_md():
    """Lee imagenes.md, ignora comentarios HTML y extrae las imágenes activas."""
    if not IMAGES_MD.exists():
        print(f"Aviso: {IMAGES_MD} no existe. Se leerá directamente la carpeta imagenes/.")
        return None

    text = IMAGES_MD.read_text(encoding="utf-8")

    # Eliminar bloques de comentarios HTML: <!-- ... --> (multilínea o en una sola línea)
    text_without_comments = re.sub(r'<!--[\s\S]*?-->', '', text)

    # Extraer imágenes en formato Markdown: ![alt](url)
    md_img_pattern = re.compile(r'!\[(.*?)\]\((.*?)\)')
    items = []

    for match in md_img_pattern.finditer(text_without_comments):
        alt_text = match.group(1).strip()
        img_path = match.group(2).strip()

        # Resolver la ruta en disco (puede ser relativa a imagenes/ o a la raíz del repositorio)
        rel_path = img_path.lstrip("./")
        file_on_disk = BASE_DIR / rel_path
        if not file_on_disk.is_file():
            # Intentar también directamente dentro de IMAGES_DIR por nombre de archivo
            filename = Path(rel_path).name
            file_on_disk = IMAGES_DIR / filename
            target_src = f"imagenes/{filename}"
            if not file_on_disk.is_file():
                file_on_disk = BASE_DIR / "buscador-magos" / "magos-img" / filename
                target_src = f"buscador-magos/magos-img/{filename}"
        else:
            target_src = rel_path

        if file_on_disk.is_file() and file_on_disk.suffix.lower() in VALID_EXTENSIONS:
            items.append({
                "src": target_src,
                "alt": alt_text or file_on_disk.stem.replace("-", " ").replace("_", " ").title()
            })
        else:
            print(f"Aviso: archivo referenciado en imagenes.md no encontrado o no válido: {img_path}")

    return items


CONSTELACION_MD = BASE_DIR / "constelacion.md"
ORIGEN = "mago"


def norm(t):
    """Igual que norm() en constelacion.html: sin tildes, minúsculas."""
    t = unicodedata.normalize("NFD", t)
    return "".join(c for c in t if not unicodedata.combining(c)).strip().lower()


def bloques(md):
    for b in re.split(r"^## ", md, flags=re.M)[1:]:
        titulo, _, cuerpo = b.partition("\n")
        yield titulo.strip(), cuerpo


def parse_constelacion_images():
    """Las imágenes que se ven efectivamente en la constelación (constelacion.md),
    con la misma lógica que constelacion.html: la carta de origen, los nodos
    definidos con "## nombre" y los nombrados en Conexiones o Grupos (estos se
    buscan en imagenes.md, también entre las comentadas)."""
    if not CONSTELACION_MD.exists():
        return None
    img_re = re.compile(r'!\[([\s\S]*?)\]\(([^)]*)\)')
    # Catálogo de imagenes.md, incluidas las comentadas.
    catalogo = {}
    if IMAGES_MD.exists():
        for titulo, cuerpo in bloques(re.sub(r"<!--|-->", "", IMAGES_MD.read_text(encoding="utf-8"))):
            m = img_re.search(cuerpo)
            if m:
                catalogo[norm(titulo)] = (m.group(1).strip(), m.group(2).strip())
    md = re.sub(r"<!--[\s\S]*?-->", "", CONSTELACION_MD.read_text(encoding="utf-8"))
    nodos, nombres, textos = {}, [ORIGEN], {}
    for titulo, cuerpo in bloques(md):
        t = norm(titulo)
        if t == "conexiones":
            for linea in cuerpo.split("\n"):
                m = re.match(r"^(.+?)\s+(<->|->|<-|--)\s+(.+?)(?:\s+:\s*.+)?$", re.sub(r"^\s*[-*+]\s+", "", linea))
                if m:
                    nombres += [norm(m.group(1)), norm(m.group(3))]
        elif t == "grupos":
            for linea in cuerpo.split("\n"):
                m = re.match(r"^(.+?):\s*(.+)$", re.sub(r"^\s*[-*+]\s+", "", linea))
                if m:
                    nombres += [norm(x) for x in m.group(2).split(",") if x.strip()]
        elif t != "lectura":
            m = img_re.search(cuerpo)
            if m:
                nodos[t] = (m.group(1).strip(), m.group(2).strip())
                # Texto de la constelación: todo el bloque menos la imagen.
                textos[t] = (cuerpo[:m.start()] + cuerpo[m.end():]).strip()
    for n in nombres:
        if n not in nodos and n in catalogo:
            nodos[n] = catalogo[n]
    items = []
    for slug, (alt, ruta) in nodos.items():
        # El pie de foto del mosaico es la descripción del catálogo, si existe.
        alt = catalogo.get(slug, (alt, ruta))[0] or alt
        rel = ruta.lstrip("./")
        if (BASE_DIR / rel).is_file():
            items.append({"src": rel, "alt": alt, "texto": textos.get(slug, "")})
        else:
            print(f"Aviso: imagen de la constelación no encontrada: {ruta}")
    return items


def get_image_files_fallback():
    """Si no hay imagenes.md, lee directamente la carpeta imagenes/."""
    if not IMAGES_DIR.exists():
        return []
    files = [
        f.name
        for f in IMAGES_DIR.iterdir()
        if f.is_file() and f.suffix.lower() in VALID_EXTENSIONS and not f.name.startswith(".")
    ]
    items = []
    for f in files:
        alt = Path(f).stem.replace("-", " ").replace("_", " ").title()
        items.append({"src": f"imagenes/{f}", "alt": alt})
    return items


def medidas(ruta):
    """Ancho y alto en píxeles (con sips, de macOS); None si no se pueden leer."""
    try:
        salida = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(ruta)],
                                capture_output=True, text=True, check=True).stdout
        w = re.search(r"pixelWidth: (\d+)", salida)
        h = re.search(r"pixelHeight: (\d+)", salida)
        return (int(w.group(1)), int(h.group(1))) if w and h else None
    except (OSError, subprocess.CalledProcessError):
        return None


def build_images_html(items):
    lines = []
    for item in items:
        safe_alt = html.escape(item["alt"], quote=True)
        featured = ' class="featured"' if item["src"] == "imagenes/mago.jpg" else ""
        # El tamaño propio permite acomodar el mosaico antes de que carguen.
        m = medidas(BASE_DIR / item["src"])
        dims = f' width="{m[0]}" height="{m[1]}"' if m else ""
        lines.append(f'    <img src="{item["src"]}" alt="{safe_alt}"{dims}{featured}>')
    return "\n".join(lines)


def update_index_html():
    if not INDEX_HTML.exists():
        print(f"Error: {INDEX_HTML} no encontrado.")
        return

    content = INDEX_HTML.read_text(encoding="utf-8")

    # Solo las imágenes que se usan efectivamente en la constelación.
    images = parse_constelacion_images()
    if images is None:
        images = parse_images_from_md()
    if images is None:
        images = get_image_files_fallback()

    random.shuffle(images)

    new_images_html = build_images_html(images)

    pattern = r'(<div class="mosaic[^"]*" id="mosaic">)[\s\S]*?(</div>)'
    replacement = f"\\1\n{new_images_html}\n  \\2"

    if not re.search(pattern, content):
        print("Error: no se encontró el div del mosaico en index.html")
        return

    updated_content = re.sub(pattern, replacement, content, count=1)
    # Textos de la constelación para el modal, por ruta de imagen.
    textos = {i["src"]: i.get("texto", "") for i in images}
    bloque = ('<script type="application/json" id="textos">'
              + json.dumps(textos, ensure_ascii=False).replace("</", "<\\/") + "</script>")
    patron_textos = r'<script type="application/json" id="textos">[\s\S]*?</script>'
    if re.search(patron_textos, updated_content):
        updated_content = re.sub(patron_textos, lambda m: bloque, updated_content, count=1)
    else:
        updated_content = updated_content.replace('  <div class="modal"', "  " + bloque + '\n\n  <div class="modal"', 1)
    INDEX_HTML.write_text(updated_content, encoding="utf-8")
    print(f"index.html actualizado con {len(images)} imágenes de la constelación.")


TODAS_HTML = BASE_DIR / "todas.html"

# Referencia bibliográfica dentro de una descripción: la primera oración (con
# fecha) y las que le siguen si hablan de técnica o colección, más el enlace.
# Lo demás (descripciones escritas por nosotros) se descarta.
FECHA = re.compile(r"\b(1[0-9]{3}|20[0-9]{2})s?\b|\b[sS]\. ?[XVI]+\b|\bsiglo\b|\ba\.\s?C\.|\bd\.\s?C\.|\bc(a)?\.\s?\d", re.I)
SOPORTE = re.compile(r"óleo|\boil\b|lienzo|tabla|temple|t[eé]mpera|grabado|engraving|aguafuerte|etching|litogra|lithograph|xilogra|woodcut|acuarela|tinta|\bink\b|pergamino|vitela|vellum|papel|paper|fotograf|photograph|albúmina|gelatin|mosaico|relieve|fresco|miniatura|manuscrit|museo|museum|museu|gallery|galleria|galería|library|biblioth|biblioteca|collection|colección|collezione|archive|archivo|inv\.|n\.º|accession|registro|lccn|folio|cartel|dominio público|cc0|wellcome|cm\)", re.I)
URL_RE = re.compile(r"https?://\S+")


def oraciones(t):
    partes = re.split(r"(?<=[.)\]])\s+(?=[A-ZÁÉÍÓÚÑ¿\"«(\[])", t)
    out = []
    for p in partes:
        # No cortar después de abreviaturas (vol., ca., Co., D.C., Ed.).
        if out and (re.search(r"\b(vol|ca|c|co|ed|eds|inc|ltd|litho|no|n\.º|nº|inv|ms|fol|trad|cat|fig|pl|pp|p)\.$", out[-1], re.I) or re.search(r"\b([A-Z]|[A-Z][a-z])\.$", out[-1])
                    or (len(out) == 1 and len(out[0]) < 40 and not FECHA.search(out[0]))):
            out[-1] += " " + p
        else:
            out.append(p)
    return [o for o in out if o.strip()]


def referencia(alt):
    urls = URL_RE.findall(alt)
    os_ = oraciones(URL_RE.sub("", alt).strip())
    if not os_ or not FECHA.search(os_[0]):
        return ""
    ref = [os_[0]]
    for o in os_[1:]:
        # Técnica o colección, pero no una oración descriptiva («que», «donde»…).
        if SOPORTE.search(o) and len(o) < 260 and not re.search(r"\b(que|donde|cuyo|cuya|cual)\b", o, re.I):
            ref.append(o)
        else:
            break
    r = " ".join(ref).strip()
    if urls:
        r += " " + urls[-1].rstrip(").,")
    return r


def referencias_constelacion():
    """Primera línea de cada obra en constelacion.md («título (autor, año)»), por archivo."""
    refs = {}
    if not CONSTELACION_MD.exists():
        return refs
    md = re.sub(r"<!--[\s\S]*?-->", "", CONSTELACION_MD.read_text(encoding="utf-8"))
    for _, cuerpo in bloques(md):
        m = re.search(r"!\[[\s\S]*?\]\(([^)]*)\)", cuerpo)
        if m:
            primera = cuerpo[m.end():].strip().split("\n")[0].strip()
            if primera:
                refs[Path(m.group(1).strip()).name] = primera
    return refs
CARPETAS_TODAS = [IMAGES_DIR, BASE_DIR / "buscador-magos" / "magos-img"]
FUENTES_ALT = [IMAGES_MD, BASE_DIR / "buscador-magos" / "mago-imagenes.md", BASE_DIR / "constelacion.md"]


def descripciones():
    """Texto alternativo por nombre de archivo, desde todos los md (también las comentadas)."""
    alts = {}
    for md in FUENTES_ALT:
        if not md.exists():
            continue
        for m in re.finditer(r'!\[([\s\S]*?)\]\(([^)]*)\)', md.read_text(encoding="utf-8")):
            nombre = Path(m.group(2).strip()).name
            if m.group(1).strip() and nombre not in alts:
                alts[nombre] = m.group(1).strip()
    return alts


def update_todas_html():
    """todas.html: todas las imágenes del proyecto, sin distinción ni destacada."""
    if not TODAS_HTML.exists():
        print(f"Aviso: {TODAS_HTML} no existe; se omite.")
        return
    alts = descripciones()
    refs = referencias_constelacion()
    items = []
    for carpeta in CARPETAS_TODAS:
        if not carpeta.exists():
            continue
        for f in sorted(carpeta.iterdir()):
            if f.is_file() and f.suffix.lower() in VALID_EXTENSIONS and not f.name.startswith("."):
                alt = alts.get(f.name) or f.stem.replace("-", " ").replace("_", " ")
                ref = refs.get(f.name) or referencia(alt)
                items.append({"src": f.relative_to(BASE_DIR).as_posix(), "alt": alt, "ref": ref})
    random.shuffle(items)
    lines = [f'    <img src="{i["src"]}" alt="{html.escape(i["alt"], quote=True)}" data-ref="{html.escape(i["ref"], quote=True)}">'
             for i in items]
    content = TODAS_HTML.read_text(encoding="utf-8")
    pattern = r'(<div class="mosaic" id="mosaic">)[\s\S]*?(</div>)'
    content = re.sub(pattern, lambda m: m.group(1) + "\n" + "\n".join(lines) + "\n  " + m.group(2), content, count=1)
    TODAS_HTML.write_text(content, encoding="utf-8")
    print(f"todas.html actualizado con {len(items)} imágenes (todas las de las carpetas).")


if __name__ == "__main__":
    update_index_html()
    update_todas_html()

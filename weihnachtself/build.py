"""Baut aus story.py und ./bilder das E-Book (EPUB 3), ein PDF und das KDP-Cover.

Aufruf:  python3 build.py
Ausgabe: ./dist/
Abhängigkeiten: Pillow, reportlab (beide nur lokal zum Bauen nötig).
"""

from __future__ import annotations

import html
import io
import sys
import uuid
import zipfile
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

import story

BASE = Path(__file__).resolve().parent
IMG_DIR = BASE / "bilder"
FONT_DIR = BASE / "fonts"
DIST = BASE / "dist"
FONT_REGULAR = FONT_DIR / "Andika-Regular.ttf"
FONT_BOLD = FONT_DIR / "Andika-Bold.ttf"

IMAGE_MAX_PX = 1600          # Kantenlänge für E-Book-Bilder
JPEG_QUALITY = 85
COLOR_TEXT = "#2b2118"
COLOR_ACCENT = "#b3261e"
COLOR_BG = "#fffaf2"

PDF_SIZE = 8.5 * 72          # 8,5 × 8,5 Zoll (KDP-Taschenbuchformat)
PDF_MARGIN = 0.6 * 72
LEADING = 1.4


# ---------------------------------------------------------------- Prüfungen

def required_images() -> list[str]:
    names = [story.COVER_IMAGE] + [p["image"] for p in story.PAGES if p["image"]]
    return names


def open_placeholders() -> list[str]:
    """Felder, die noch Platzhalter in [eckigen Klammern] enthalten."""
    fields = ("AUTHOR", "PUBLISHER_NAME", "PUBLISHER_ADDRESS", "CONTACT")
    return [f for f in fields if "[" in getattr(story, f)]


def validate() -> list[str]:
    """Liefert eine Liste von Problemen; leer = alles in Ordnung."""
    problems = []
    for name in required_images():
        if not (IMG_DIR / name).is_file():
            problems.append(f"Bild fehlt: bilder/{name}")
    gap = 0
    for i, page in enumerate(story.PAGES, start=1):
        gap = 0 if page["image"] else gap + 1
        if gap >= 3:
            problems.append(f"Seite {i}: drei Textseiten ohne Bild hintereinander")
    for font in (FONT_REGULAR, FONT_BOLD):
        if not font.is_file():
            problems.append(f"Schrift fehlt: {font.name}")
    return problems


# ---------------------------------------------------------------- Bilder

# Abweichender oberer Rand für den Quadrat-Ausschnitt (Anteil der Bildhöhe)
CROP_TOP = {"s27_rentier.jpg": 0.14, "cover.jpg": 0.12}


def square_crop(im: Image.Image, top_fraction: float | None = None) -> Image.Image:
    """Quadratischer Ausschnitt; bei Hochformat standardmäßig unten verankert,
    weil Gamma oben Freiraum für Text lässt und die Motive unten liegen."""
    side = min(im.width, im.height)
    left = (im.width - side) // 2
    if im.height > im.width:
        top = im.height - side if top_fraction is None else int(im.height * top_fraction)
        top = min(top, im.height - side)
    else:
        top = (im.height - side) // 2
    return im.crop((left, top, left + side, top + side))


def load_image(name: str, max_px: int = IMAGE_MAX_PX) -> bytes:
    with Image.open(IMG_DIR / name) as im:
        im = square_crop(im.convert("RGB"), CROP_TOP.get(name))
        im.thumbnail((max_px, max_px), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=JPEG_QUALITY, optimize=True, progressive=False)
        return buf.getvalue()


def wrap_lines(draw: ImageDraw.ImageDraw, text: str, font, max_w: int) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = f"{cur} {w}".strip()
        if draw.textlength(test, font=font) <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def build_cover(w: int = 1600, h: int = 2560, k: float = 1.0) -> bytes:
    """Cover mit Titel im Himmel. Standard: KDP-E-Book 1600 × 2560 px (1,6 : 1).
    k skaliert die Schriftgrößen (für das quadratische PDF-Cover)."""
    with Image.open(IMG_DIR / story.COVER_IMAGE) as art:
        art = art.convert("RGB")
        scale = max(w / art.width, h / art.height)
        art = art.resize((round(art.width * scale), round(art.height * scale)), Image.LANCZOS)
        left = (art.width - w) // 2
        cover = art.crop((left, 0, left + w, h))
    draw = ImageDraw.Draw(cover)
    title_font = ImageFont.truetype(str(FONT_BOLD), int(160 * k))
    sub_font = ImageFont.truetype(str(FONT_BOLD), int(66 * k))
    author_font = ImageFont.truetype(str(FONT_REGULAR), int(64 * k))

    def shadow_text(x, y, text, font, fill):
        for dx, dy in ((5, 5), (3, 3)):
            draw.text((x + dx, y + dy), text, font=font, fill="#0b1f3a")
        draw.text((x, y), text, font=font, fill=fill)

    y = int(140 * k)
    title_w = min(w - 200, int(1300 * k))  # gleicher Zeilenfall auf beiden Covern
    for line in wrap_lines(draw, story.TITLE, title_font, title_w):
        tw = draw.textlength(line, font=title_font)
        shadow_text((w - tw) / 2, y, line, title_font, "#b3261e")
        y += int(185 * k)
    # Untertitel auf halbtransparentem Band für Kontrast
    sub_lines = story.SUBTITLE_LINES
    line_h = int(86 * k)
    box_w = max(draw.textlength(l, font=sub_font) for l in sub_lines) + 80 * k
    box = (int((w - box_w) / 2), y + int(45 * k), int((w + box_w) / 2),
           y + int(45 * k) + line_h * len(sub_lines) + int(36 * k))
    overlay = Image.new("RGBA", cover.size, (0, 0, 0, 0))
    ImageDraw.Draw(overlay).rounded_rectangle(box, radius=int(30 * k), fill=(15, 42, 74, 200))
    cover.paste(Image.alpha_composite(cover.convert("RGBA"), overlay).convert("RGB"))
    draw = ImageDraw.Draw(cover)
    y = box[1] + int(14 * k)
    for line in sub_lines:
        tw = draw.textlength(line, font=sub_font)
        draw.text(((w - tw) / 2, y), line, font=sub_font, fill="#ffffff")
        y += line_h

    band_h = int(150 * k)
    draw.rectangle([0, h - band_h, w, h], fill="#0f2a4a")
    tw = draw.textlength(story.AUTHOR, font=author_font)
    draw.text(((w - tw) / 2, h - band_h + int(38 * k)), story.AUTHOR, font=author_font, fill="#ffffff")

    buf = io.BytesIO()
    cover.save(buf, "JPEG", quality=90)
    return buf.getvalue()


# ---------------------------------------------------------------- EPUB

CSS = f"""
@font-face {{ font-family: "Andika"; src: url(fonts/Andika-Regular.ttf); }}
@font-face {{ font-family: "Andika"; font-weight: bold; src: url(fonts/Andika-Bold.ttf); }}
body {{ font-family: "Andika", sans-serif; color: {COLOR_TEXT}; margin: 0 4%; }}
div.page {{ text-align: center; }}
div.pic {{ margin: 0.5em 0 0.8em 0; text-align: center; }}
div.pic img {{ max-width: 100%; max-height: 55vh; height: auto; border-radius: 0.6em; }}
p.line {{ font-size: 1.55em; line-height: 1.55; margin: 0 0 0.25em 0; text-indent: 0;
          text-align: left; }}
div.textonly p.line {{ font-size: 1.85em; text-align: center; }}
p.ende {{ font-size: 2.2em; font-weight: bold; color: {COLOR_ACCENT}; text-align: center;
          margin-top: 1em; }}
h1 {{ font-size: 2.3em; text-align: center; color: {COLOR_ACCENT}; margin: 1.2em 0 0.3em 0; }}
h2 {{ font-size: 1.7em; text-align: center; color: {COLOR_ACCENT}; }}
p.center {{ text-align: center; font-size: 1.3em; line-height: 1.5; }}
p.small {{ font-size: 0.9em; line-height: 1.5; text-align: left; }}
ol.fragen li {{ font-size: 1.45em; line-height: 1.6; margin-bottom: 0.4em; text-align: left; }}
"""


def xhtml(title: str, body: str) -> str:
    return f"""<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="de" xml:lang="de">
<head><meta charset="utf-8"/><title>{html.escape(title)}</title>
<link rel="stylesheet" type="text/css" href="style.css"/></head>
<body>{body}</body></html>
"""


def page_body(page: dict, number: int) -> str:
    parts = []
    cls = "page" if page["image"] else "page textonly"
    parts.append(f'<div class="{cls}">')
    if page["image"]:
        alt = html.escape(page["text"][0]) if page["text"] else "Bild"
        parts.append(f'<div class="pic"><img src="images/{page["image"]}" alt="{alt}"/></div>')
    for line in page["text"]:
        if line == "ENDE":
            parts.append('<p class="ende">ENDE</p>')
        elif line:
            parts.append(f'<p class="line">{html.escape(line)}</p>')
        else:
            parts.append('<p class="line">&#160;</p>')
    parts.append("</div>")
    return "\n".join(parts)


def imprint_lines() -> list[str]:
    """Inhalt des Impressums – eine Quelle für EPUB und PDF."""
    year = date.today().year
    lines = [
        story.TITLE,
        story.SUBTITLE,
        story.EDITION,
        "",
        f"© {year} {story.AUTHOR}",
        "Alle Rechte vorbehalten. Nachdruck, auch auszugsweise, nur mit Genehmigung.",
        "",
        "Text: " + story.AUTHOR,
        "Illustrationen: mit KI erstellt (Gamma) und für das Buch zugeschnitten.",
        "Alle Figuren und Handlungen sind frei erfunden.",
        "Schrift: Andika, © SIL International, SIL Open Font License 1.1",
        "",
        "Herausgeber und verantwortlich für den Inhalt:",
        story.PUBLISHER_NAME,
        story.PUBLISHER_ADDRESS,
        "Kontakt: " + story.CONTACT,
    ]
    if story.ISBN:
        lines.append("ISBN " + story.ISBN)
    lines += ["", story.AGE]
    return lines


def front_pages() -> list[tuple[str, str, str]]:
    title = (
        f'<h1>{html.escape(story.TITLE)}</h1>'
        f'<p class="center">{html.escape(story.SUBTITLE)}</p>'
        f'<p class="center">{html.escape(story.AUTHOR)}</p>'
        f'<div class="pic"><img src="images/s01_flitz_dorf.jpg" alt="Der Elf Flitz im Schnee"/></div>'
    )
    tipps = (
        "<h2>Für Eltern und Lehrkräfte</h2>"
        '<p class="center">Diese Geschichte ist für Kinder in der 1. und 2. Klasse.</p>'
        '<p class="center">Die Sätze sind kurz. Jede Zeile ist ein Satz.</p>'
        '<p class="center">Lesen Sie abwechselnd: ein Satz Sie, ein Satz Ihr Kind.</p>'
        '<p class="center">Am Ende gibt es Fragen zur Geschichte.</p>'
    )
    return [("titel", "Titel", title), ("hinweis", "Hinweis", tipps)]


def back_pages() -> list[tuple[str, str, str]]:
    items = "".join(f"<li>{html.escape(q)}</li>" for q in story.QUESTIONS)
    fragen = f'<h2>Fragen zur Geschichte</h2><ol class="fragen">{items}</ol>'
    body = "<br/>".join(html.escape(l) if l else "" for l in imprint_lines())
    impressum = f'<h2>Impressum</h2><p class="small">{body}</p>'
    return [("fragen", "Fragen zur Geschichte", fragen), ("impressum", "Impressum", impressum)]


def build_epub(target: Path, cover_jpg: bytes) -> None:
    book_id = f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_URL, story.TITLE)}"
    docs: list[tuple[str, str, str]] = front_pages()
    for i, page in enumerate(story.PAGES, start=1):
        docs.append((f"seite{i:02d}", f"Seite {i}", page_body(page, i)))
    docs += back_pages()

    images = sorted({p["image"] for p in story.PAGES if p["image"]} | {"s01_flitz_dorf.jpg"})

    manifest = [
        '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>',
        '<item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>',
        '<item id="css" href="style.css" media-type="text/css"/>',
        '<item id="f1" href="fonts/Andika-Regular.ttf" media-type="font/ttf"/>',
        '<item id="f2" href="fonts/Andika-Bold.ttf" media-type="font/ttf"/>',
        '<item id="cover-image" href="images/cover_kdp.jpg" media-type="image/jpeg" properties="cover-image"/>',
        '<item id="cover" href="cover.xhtml" media-type="application/xhtml+xml"/>',
    ]
    for n, name in enumerate(images):
        manifest.append(f'<item id="img{n}" href="images/{name}" media-type="image/jpeg"/>')
    spine = ['<itemref idref="cover" linear="yes"/>']
    for doc_id, _, _ in docs:
        manifest.append(f'<item id="{doc_id}" href="{doc_id}.xhtml" media-type="application/xhtml+xml"/>')
        spine.append(f'<itemref idref="{doc_id}"/>')

    modified = date.today().isoformat() + "T00:00:00Z"
    opf = f"""<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="de">
 <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
  <dc:identifier id="bookid">{book_id}</dc:identifier>
  <dc:title>{html.escape(story.TITLE)}</dc:title>
  <dc:creator>{html.escape(story.AUTHOR)}</dc:creator>
  <dc:language>{story.LANGUAGE}</dc:language>
  <meta property="dcterms:modified">{modified}</meta>
  <meta name="cover" content="cover-image"/>
 </metadata>
 <manifest>
  {chr(10).join(manifest)}
 </manifest>
 <spine toc="ncx">
  {chr(10).join(spine)}
 </spine>
</package>
"""
    toc_entries = [("titel", "Titel"), ("seite01", "Die Geschichte"),
                   ("fragen", "Fragen zur Geschichte"), ("impressum", "Impressum")]
    nav_items = "".join(f'<li><a href="{d}.xhtml">{t}</a></li>' for d, t in toc_entries)
    nav = xhtml("Inhalt", f'<nav epub:type="toc" id="toc"><h2>Inhalt</h2><ol>{nav_items}</ol></nav>')
    ncx_points = "".join(
        f'<navPoint id="n{i}" playOrder="{i}"><navLabel><text>{t}</text></navLabel>'
        f'<content src="{d}.xhtml"/></navPoint>'
        for i, (d, t) in enumerate(toc_entries, start=1)
    )
    ncx = f"""<?xml version="1.0" encoding="utf-8"?>
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
<head><meta name="dtb:uid" content="{book_id}"/></head>
<docTitle><text>{html.escape(story.TITLE)}</text></docTitle>
<navMap>{ncx_points}</navMap></ncx>
"""
    cover_doc = xhtml(story.TITLE, '<div class="pic"><img src="images/cover_kdp.jpg" alt="Cover"/></div>')
    container = """<?xml version="1.0" encoding="utf-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>
"""
    with zipfile.ZipFile(target, "w") as z:
        z.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", compress_type=zipfile.ZIP_STORED)
        z.writestr("META-INF/container.xml", container, compress_type=zipfile.ZIP_DEFLATED)
        add = lambda p, d: z.writestr(f"OEBPS/{p}", d, compress_type=zipfile.ZIP_DEFLATED)
        add("content.opf", opf)
        add("nav.xhtml", nav)
        add("toc.ncx", ncx)
        add("style.css", CSS)
        add("cover.xhtml", cover_doc)
        add("fonts/Andika-Regular.ttf", FONT_REGULAR.read_bytes())
        add("fonts/Andika-Bold.ttf", FONT_BOLD.read_bytes())
        add("images/cover_kdp.jpg", cover_jpg)
        for name in images:
            add(f"images/{name}", load_image(name))
        for doc_id, title, body in docs:
            add(f"{doc_id}.xhtml", xhtml(title, body))


# ---------------------------------------------------------------- PDF

def fit_font(lines: list[str], max_w: float, max_h: float, start: float, minimum: float,
             nowrap_min: float | None = None):
    """Größte Schriftgröße, bei der alle Zeilen passen.

    Bevorzugt eine Größe ohne Zeilenumbruch innerhalb eines Satzes,
    weil Leseanfänger mit „ein Satz = eine Zeile" leichter lesen.
    """
    def wrap_all(size):
        out = []
        for line in lines:
            out += wrap_pdf(line, size, max_w) if line else [""]
        return out

    size = start
    while size >= (nowrap_min or minimum):
        wrapped = wrap_all(size)
        if len(wrapped) == len(lines) and len(wrapped) * size * LEADING <= max_h:
            return size, wrapped
        size -= 0.5
    size = start
    while size > minimum:
        wrapped = wrap_all(size)
        if len(wrapped) * size * LEADING <= max_h:
            return size, wrapped
        size -= 0.5
    return minimum, wrap_all(minimum)


def wrap_pdf(text: str, size: float, max_w: float) -> list[str]:
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = f"{cur} {w}".strip()
        if pdfmetrics.stringWidth(test, "Andika", size) <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def build_pdf(target: Path, cover_jpg: bytes) -> None:
    pdfmetrics.registerFont(TTFont("Andika", str(FONT_REGULAR)))
    pdfmetrics.registerFont(TTFont("Andika-Bold", str(FONT_BOLD)))
    s, m = PDF_SIZE, PDF_MARGIN
    c = canvas.Canvas(str(target), pagesize=(s, s))
    c.setTitle(story.TITLE)
    c.setAuthor(story.AUTHOR)
    text_col, accent = HexColor(COLOR_TEXT), HexColor(COLOR_ACCENT)

    def background():
        c.setFillColor(HexColor(COLOR_BG))
        c.rect(0, 0, s, s, stroke=0, fill=1)

    def page_number(n: int):
        c.setFont("Andika", 12)
        c.setFillColor(text_col)
        c.drawCentredString(s / 2, m / 2, str(n))

    def centered(lines, y, font, size, color, leading=1.4):
        c.setFont(font, size)
        c.setFillColor(color)
        for line in lines:
            c.drawCentredString(s / 2, y, line)
            y -= size * leading
        return y

    # Cover: eigenes quadratisches Layout
    square_cover = build_cover(2000, 2000, 0.95)
    c.drawImage(ImageReader(io.BytesIO(square_cover)), 0, 0, s, s)
    c.showPage()

    # Titelseite
    background()
    y = centered(wrap_pdf(story.TITLE, 34, s - 2 * m), s - m - 30, "Andika-Bold", 34, accent, 1.25)
    y = centered([story.SUBTITLE], y - 10, "Andika", 18, text_col)
    centered([story.AUTHOR], y - 10, "Andika", 16, text_col)
    img = ImageReader(io.BytesIO(load_image("s01_flitz_dorf.jpg", 1200)))
    size = s - 2 * m - 160
    c.drawImage(img, (s - size) / 2, m + 10, size, size)
    c.showPage()

    for n, page in enumerate(story.PAGES, start=1):
        background()
        lines = page["text"]
        text_w = s - 2 * m
        if page["image"]:
            img_size = s * 0.45
            top = s - m * 0.7
            img = ImageReader(io.BytesIO(load_image(page["image"], 1200)))
            c.drawImage(img, (s - img_size) / 2, top - img_size, img_size, img_size)
            area_top = top - img_size - 18
            fsize, wrapped = fit_font(lines, text_w, area_top - m * 0.9, 26, 18, nowrap_min=19)
            # Block zentrieren, Zeilen linksbündig (feste Zeilenanfänge helfen beim Lesen)
            block_w = max(pdfmetrics.stringWidth(l, "Andika", fsize) for l in wrapped)
            x = (s - block_w) / 2
            y = area_top - fsize
            c.setFont("Andika", fsize)
            c.setFillColor(text_col)
            for line in wrapped:
                c.drawString(x, y, line)
                y -= fsize * LEADING
        else:
            fsize, wrapped = fit_font(lines, text_w, s - 2 * m, 32, 22, nowrap_min=25)
            block_h = len(wrapped) * fsize * LEADING
            y = (s + block_h) / 2 - fsize
            for line in wrapped:
                if line == "ENDE":
                    c.setFont("Andika-Bold", fsize * 1.3)
                    c.setFillColor(accent)
                else:
                    c.setFont("Andika", fsize)
                    c.setFillColor(text_col)
                c.drawCentredString(s / 2, y, line)
                y -= fsize * LEADING
        page_number(n)
        c.showPage()

    # Fragen
    background()
    y = centered(["Fragen zur Geschichte"], s - m - 20, "Andika-Bold", 28, accent)
    c.setFont("Andika", 20)
    c.setFillColor(text_col)
    y -= 20
    for i, q in enumerate(story.QUESTIONS, start=1):
        c.drawString(m, y, f"{i}. {q}")
        y -= 20 * 1.9
    c.showPage()

    # Impressum
    background()
    y = centered(["Impressum"], s - m - 20, "Andika-Bold", 24, accent)
    c.setFont("Andika", 12)
    c.setFillColor(text_col)
    y -= 16
    for line in imprint_lines():
        c.drawString(m, y, line)
        y -= 18 if line else 10
    c.showPage()
    c.save()


# ---------------------------------------------------------------- main

def main() -> int:
    problems = validate()
    if problems:
        print("Build abgebrochen:\n  " + "\n  ".join(problems), file=sys.stderr)
        return 1
    pending = open_placeholders()
    if pending:
        print("WARNUNG – noch nicht veröffentlichungsreif, Platzhalter in story.py: "
              + ", ".join(pending), file=sys.stderr)
    DIST.mkdir(exist_ok=True)
    cover = build_cover()
    (DIST / "cover_kdp_1600x2560.jpg").write_bytes(cover)
    build_epub(DIST / "flitz-und-der-verlorene-kompass.epub", cover)
    build_pdf(DIST / "flitz-und-der-verlorene-kompass.pdf", cover)
    print("Fertig:", ", ".join(sorted(p.name for p in DIST.iterdir())))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Tests für Inhalt und Build.  Aufruf:  python3 -m pytest -q  (im Ordner weihnachtself)"""

import re
import zipfile

import pytest
from PIL import Image

import build
import story

MAX_WORDS_PER_LINE = 9


def test_every_third_page_has_an_image_at_latest():
    gap = 0
    for i, page in enumerate(story.PAGES, start=1):
        gap = 0 if page["image"] else gap + 1
        assert gap < 3, f"Seite {i}: zu viele Textseiten ohne Bild"


@pytest.mark.parametrize("page", story.PAGES)
def test_lines_are_short_for_first_readers(page):
    for line in page["text"]:
        words = re.findall(r"[A-Za-zÄÖÜäöüß]+", line)
        assert len(words) <= MAX_WORDS_PER_LINE, line


def test_no_nested_sentences():
    # Kein Komma-Nebensatz-Muster wie „, weil" / „, dass" / „, der" usw.
    pattern = re.compile(r",\s*(weil|dass|obwohl|nachdem|der|die|das|welche[rs]?)\b")
    for page in story.PAGES:
        for line in page["text"]:
            assert not pattern.search(line), line


def test_no_protected_names():
    text = " ".join(" ".join(p["text"]) for p in story.PAGES).lower()
    for name in ("rudolph", "rudolf", "elf on the shelf", "santa", "grinch"):
        assert name not in text


def test_square_crop_anchors_portrait_at_bottom():
    im = Image.new("RGB", (100, 200), "white")
    im.paste((255, 0, 0), (0, 100, 100, 200))  # untere Hälfte rot
    out = build.square_crop(im)
    assert out.size == (100, 100)
    assert out.getpixel((50, 50)) == (255, 0, 0)


def test_fit_font_prefers_no_wrapping():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    pdfmetrics.registerFont(TTFont("Andika", str(build.FONT_REGULAR)))
    lines = ["Da fällt der Kompass aus seiner Tasche."]
    size, wrapped = build.fit_font(lines, 300, 500, 30, 12)
    assert len(wrapped) == 1
    assert pdfmetrics.stringWidth(wrapped[0], "Andika", size) <= 300


@pytest.mark.skipif(build.validate() != [], reason="Bilder fehlen – Build-Test übersprungen")
def test_build_produces_valid_outputs(tmp_path, monkeypatch):
    monkeypatch.setattr(build, "DIST", tmp_path)
    assert build.main() == 0
    epub = tmp_path / "flitz-und-der-verlorene-kompass.epub"
    with zipfile.ZipFile(epub) as z:
        names = z.namelist()
        assert names[0] == "mimetype"
        assert z.getinfo("mimetype").compress_type == zipfile.ZIP_STORED
        assert "OEBPS/content.opf" in names
        # Regression: Coverbild darf auch als Innenbild genutzt werden, ohne doppelte ZIP-Einträge
        assert len(names) == len(set(names))
    with Image.open(tmp_path / "cover_kdp_1600x2560.jpg") as cover:
        assert cover.size == (1600, 2560)
    assert (tmp_path / "flitz-und-der-verlorene-kompass.pdf").stat().st_size > 0


def test_imprint_contains_required_fields():
    text = "\n".join(build.imprint_lines())
    for value in (story.PUBLISHER_NAME, story.PUBLISHER_ADDRESS, story.AUTHOR, story.EDITION):
        assert value in text
    assert "KI" in text  # Transparenzhinweis zu den Illustrationen


def test_placeholders_are_reported(monkeypatch):
    monkeypatch.setattr(story, "AUTHOR", "Erika Beispiel")
    assert "AUTHOR" not in build.open_placeholders()
    monkeypatch.setattr(story, "AUTHOR", "[Name]")
    assert "AUTHOR" in build.open_placeholders()

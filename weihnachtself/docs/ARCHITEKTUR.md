# Architektur

```
story.py ──┐
bilder/ ───┼──> build.py ──> dist/*.epub  (EPUB 3, reflowable, eingebettete Schrift)
fonts/ ────┘                 dist/*.pdf   (reportlab, 8,5 × 8,5 Zoll)
                             dist/cover_kdp_1600x2560.jpg (Pillow)
```

- **story.py** – reine Daten: Titel, Seiten (Text + Bilddatei), Fragen. Keine Logik.
- **build.py** – Validierung (`validate`), Bildaufbereitung (`square_crop`, `load_image`),
  Cover (`build_cover`), EPUB (`build_epub`), PDF (`build_pdf`).
  Die Gamma-Bilder sind 3:4-Hochformate mit freier Fläche oben; sie werden quadratisch,
  unten verankert zugeschnitten (`CROP_TOP` für Ausnahmen).
- **test_book.py** – pytest-Tests für Inhalt und Build.
- Keine Netzwerkzugriffe, keine Laufzeitabhängigkeiten im E-Book (kein JavaScript).

# Flitz und der verlorene Kompass

Weihnachtliches Erstlesebuch für Kinder der 1. und 2. Klasse (ca. 6–8 Jahre), vorbereitet
für Amazon Kindle Direct Publishing (KDP).

**Inhalt:** Der Weihnachtself Flitz treibt Schabernack bei Familie Berg und verliert dabei seinen
magischen Kompass. Ohne ihn öffnet sich die Elfentür nicht mehr. Heimlich reist er zum Nordpol:
in Mamas Handtasche, im Kofferraum, in einem Lastwagen, in einem Koffer im Flugzeug, auf
Holzlöffel-Skiern und am Ende auf dem Rücken des Rentiers Lumo mit der leuchtenden roten Nase.

## Fertige Dateien (`dist/`)

| Datei | Zweck |
|---|---|
| `flitz-und-der-verlorene-kompass.epub` | E-Book für KDP (EPUB 3, mit EPUBCheck 5.2.1 geprüft) |
| `cover_kdp_1600x2560.jpg` | E-Book-Cover für KDP (1600 × 2560 px, 1,6 : 1) |
| `flitz-und-der-verlorene-kompass.pdf` | Vorschau-/Druck-PDF, 8,5 × 8,5 Zoll, 36 Seiten |

## Eckdaten

- 32 Geschichtsseiten plus Titel, Hinweisseite, Fragen zur Geschichte und Impressum
- 15 Illustrationen auf 17 Seiten; spätestens jede dritte Seite hat ein Bild (wird getestet)
- Ein kurzer Hauptsatz pro Zeile, keine Nebensätze (wird getestet)
- Schrift **Andika** (SIL, extra für Leseanfänger entwickelt), 22–32 pt im PDF

## Neu bauen

```bash
pip install pillow reportlab pytest   # nur zum Bauen nötig
python3 build.py                      # erzeugt dist/
python3 -m pytest -q                  # Tests
```

Texte stehen in `story.py`, Bilder in `bilder/`. Vor der Veröffentlichung in `story.py`
den Platzhalter `AUTHOR` ersetzen und im Impressum die Anschrift eintragen
(siehe `docs/KDP_VEROEFFENTLICHUNG.md`).

## Weitere Dokumente

- `docs/KDP_VEROEFFENTLICHUNG.md` – Schritt-für-Schritt-Anleitung für den Upload
- `docs/FORMALE_ANGABEN.md` – Pflichtangaben, Pseudonym, Pflichtexemplare
- `docs/ARCHITEKTUR.md` – Aufbau des Build-Prozesses
- `docs/security/SECURITY_ASSESSMENT.md` – Rechte-, Datenschutz- und Risikobewertung
- `CHANGELOG.md`

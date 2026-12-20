# Veröffentlichung bei Amazon KDP

## Vor dem Upload (Pflicht)
1. In `story.py` `AUTHOR` ersetzen (Name oder Pseudonym) und `python3 build.py` ausführen.
2. Impressum: Anschrift eintragen (Impressumspflicht für in Deutschland ansässige Anbieter).
3. Alle Seiten einmal Korrektur lesen, am besten mit einem Kind zusammen.

## E-Book anlegen (kdp.amazon.com › „+ Erstellen“ › „Kindle E-Book“)
- **Sprache:** Deutsch
- **Titel / Untertitel:** Flitz und der verlorene Kompass / Eine Weihnachtsgeschichte zum Selberlesen
- **Kategorien:** Kinderbücher › Feiertage › Weihnachten; Kinderbücher › Erstlesebücher
- **Altersgruppe:** 6–8 Jahre
- **KI-generierte Inhalte:** KDP fragt danach. Wahrheitsgemäß angeben: *Bilder: KI-generiert
  (Gamma)*; *Text*: je nach eigener Überarbeitung „KI-unterstützt“ oder „KI-generiert“.
- **Manuskript:** `dist/flitz-und-der-verlorene-kompass.epub`
- **Cover:** `dist/cover_kdp_1600x2560.jpg`
- Danach im **Kindle Previewer** (Online-Vorschau bei KDP) Tablet- und Telefonansicht prüfen.

## Hinweis zum Format
Das EPUB ist *reflowable*: Leser können die Schrift weiter vergrößern. Bild und Text stehen
pro Seite zusammen. Wer ein festes Bilderbuch-Layout (Doppelseiten) möchte, kann das PDF in
den kostenlosen **Kindle Kids' Book Creator** importieren.

## Taschenbuch (optional)
Das PDF hat 8,5 × 8,5 Zoll ohne Beschnittzugabe. Für ein KDP-Taschenbuch braucht man eine
Beschnittzugabe (0,125 Zoll) und ein Umschlag-PDF mit Buchrücken. Das ist noch **nicht** umgesetzt.

# Betrieb und Wartung

## Typischer Ablauf zur Jahreshauptversammlung

1. Alle abgegebenen PDFs (WhatsApp, E-Mail) in einem Ordner sammeln.
2. In der Fangauswertung **Ordner einlesen …** wählen.
3. Reiter **Prüfung** durchsehen: Lesefehler, Doppelabgaben, ungewöhnliche Längen klären.
4. Kernaussagen über **Kernaussagen kopieren** in den Bericht übernehmen, Details über
   **Excel-Export …**.
5. **Behördenbericht …** erstellen, PDF prüfen (insbesondere Abschnitt „Sonstige“: dort stehen die
   Freitext-Angaben der Mitglieder), unterschreiben und an die Behörde senden.
6. Exportdateien nach Gebrauch löschen bzw. nur im Vorstand ablegen (personenbezogene Daten).

## Beispielbericht neu erzeugen

```
node tools/make_sample_season.mjs ../index.html %TEMP%\saison 40
python -m fangauswertung --bericht 2027 docs\beispiel\Beispiel_Jahresfangbericht_2027.pdf %TEMP%\saison
```

Die veröffentlichte Beispieldatei trägt zusätzlich den roten Hinweis „BEISPIEL“
(`render_pdf(..., remark=...)`).

## Protokoll

Technische Fehler werden protokolliert unter
`%LOCALAPPDATA%\ASV\Fangauswertung\fangauswertung.log`. Das Protokoll enthält keine Fangdaten,
kann aber Dateinamen und Pfade enthalten.

## Neues Saisonjahr / Änderungen der App

- Ändern sich Strecken, Arten oder Klassengrenzen in der App, `fangauswertung/config.py`
  entsprechend anpassen.
- Ändert sich das PDF-Layout, Test-PDFs neu erzeugen und Tests laufen lassen:
  ```
  node tools/make_fixtures.mjs ../index.html tests/fixtures
  python -m pytest
  ```
- Die Anwendung kann mehrere Jahre gleichzeitig laden; der Jahresfilter trennt sie.

## Abhängigkeiten aktualisieren

1. In einer frischen Umgebung `pip install pdfplumber PySide6-Essentials matplotlib openpyxl`
   ausführen und mit `pip freeze` die neuen Versionen in `requirements.txt` übernehmen.
2. `python -m pip_audit -r requirements.txt` und `python -m pytest` ausführen.
3. Versionsnummer in `fangauswertung/__init__.py` und `version_info.txt` erhöhen, `CHANGELOG.md`
   ergänzen.

Der Windows-Build führt Lint, Tests und `pip-audit` bei jedem Lauf erneut aus und bricht bei
bekannten Schwachstellen ab.

# Architektur

## Überblick

Eigenständige Desktop-Anwendung in Python 3 mit Qt-Oberfläche (PySide6). Keine Server, keine
Datenbank, keine Netzwerkzugriffe. Eingabe sind PDF-Dateien, Ausgabe ist die Anzeige und optional
eine Excel-Datei.

```
PDF-Dateien ──► parser.py ──► models.FishingList ──► analysis.Dataset ──► analysis.View (Filter)
                                                                             │
                                          gui/main_window.py ◄──────────────┤
                                          export.py (xlsx)  ◄────────────────┤
                         authority_report.py (PDF + xlsx, nur Summen) ◄──────┘
```

## Module

| Modul | Aufgabe |
|---|---|
| `fangauswertung/config.py` | Stammdaten (Strecken, Arten, Klassengrenzen, Prüfgrenzen, Schutzgrenzen). Spiegelt die Konfiguration der Fangliste-App. |
| `fangauswertung/models.py` | Datenklassen `Catch`, `FishingList`, Ausnahme `ParseError` |
| `fangauswertung/parser.py` | Liest ein PDF über pdfplumber, gruppiert Wörter zu Zeilen und ordnet sie über ihre x-Position den Spalten zu |
| `fangauswertung/analysis.py` | Datenbestand (inkl. Ersetzen von Doppelabgaben), Filter, alle Auswertungen und Prüfungen als reine Funktionen |
| `fangauswertung/export.py` | Excel-Arbeitsmappe (openpyxl) mit Entschärfung von Formeln |
| `fangauswertung/authority_report.py` | Kumulierter Behördenbericht: Datenmodell (`build_report`), PDF (reportlab) und Excel; nur Summen |
| `fangauswertung/gui/` | Hauptfenster, Tabellen- und Diagrammhilfen (Matplotlib im Qt-Fenster) |
| `fangauswertung/__main__.py` | Start, Stil, Protokollierung, globale Fehlerbehandlung |
| `tools/make_fixtures.mjs` | Erzeugt Test-PDFs mit dem Original-PDF-Code aus `../index.html` |
| `tools/make_sample_season.mjs` | Erzeugt fiktive Fanglisten einer Saison (Beispielbericht) |
| `tools/app_modules.mjs` | Lädt die PDF-Module der App für die beiden Generatoren |

## Datenquelle im PDF

| PDF-Abschnitt | Verwendung |
|---|---|
| Kopfzeile „Fangliste JJJJ · Verein“ | Jahr, Verein; fehlt sie, wird die Datei abgelehnt |
| „Name: … · Mitgliedsnr.: … Erstellt: …“ | Mitglied, Zeitstempel (für Doppelabgaben) |
| „Übersicht“ | Gegenprüfung der Summen je Strecke |
| „Angeltage“ | erfolgreiche/erfolglose Angeltage je Monat (Zuordnung über Spaltenmitte) |
| „Fangbuch – alle Einträge“ | Einzelfänge (Datum, Strecke, Art, Länge, Verbleib, Notiz); Spaltenanfänge 36/94/214/309/349/399/461 pt aus dem Layout der App |

Die Streckenblöcke mit Größenklassen werden nicht gelesen, weil das Fangbuch dieselben Daten
vollständiger enthält; die Größenklassen werden aus den Längen neu berechnet.

**Abhängigkeit zur App:** Ändert sich das PDF-Layout der App (Spaltenbreiten, Überschriften), muss
`parser.py` angepasst werden. Die Integrationstests mit erzeugten PDFs decken das auf
(`node tools/make_fixtures.mjs ../index.html tests/fixtures`, danach `pytest`).

## Entwurfsentscheidungen

- **Fachlogik ohne GUI-Abhängigkeit:** `parser`, `analysis`, `export` sind ohne Qt testbar.
- **Einlesen im Hintergrund-Thread**, damit die Oberfläche bei vielen PDFs bedienbar bleibt.
- **Keine Persistenz:** Daten liegen nur im Arbeitsspeicher (Datenminimierung); gespeichert wird
  nur auf ausdrücklichen Export.
- **Eine Datei für Windows** (PyInstaller „onefile“), damit Vorstandsmitglieder nichts installieren
  müssen.
- **Diagramme mit fester Farbbedeutung:** Blau = entnommen/erfolgreich, Orange = zurück/ohne Erfolg;
  alle Diagrammwerte stehen zusätzlich in Tabellen.
- **Behördenbericht getrennt vom Vorstandsexport:** eigenes Datenmodell, das nur Summen enthält;
  er wird immer aus allen Listen eines Jahres gebildet (GUI-Filter wirken nicht), damit keine
  unvollständigen Zahlen gemeldet werden.

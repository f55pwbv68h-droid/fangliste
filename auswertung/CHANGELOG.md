# Änderungsprotokoll

Format nach [Keep a Changelog](https://keepachangelog.com/de/1.1.0/), Versionierung nach SemVer.

## [1.0.0] – 2026-12-19

### Neu
- Einlesen von PDF-Fanglisten der Fangliste-App (Kopfdaten, Übersicht, Angeltage, Fangbuch) über
  Textpositionen; Ablehnung fremder, beschädigter oder zu großer Dateien.
- Auswertungen: Kennzahlen, Kernaussagen, Monate, Wochentage, Strecken, Fischarten, Größenklassen,
  Art × Strecke, Art × Monat, Mitglieder, Fangbuch, Plausibilitätsprüfung.
- Filter nach Jahr, Strecke, Fischart, Mitglied; Doppelabgaben werden durch die neueste ersetzt.
- Excel-Export mit Schutz vor Formel-Injection.
- Windows-Build als einzelne `Fangauswertung.exe` über GitHub Actions; Startskript
  `start_windows.bat` für den Betrieb aus dem Quellcode.
- Tests (Unit, Integration mit echten App-PDFs, Sicherheit, GUI-Rauchtest); Testdaten-Generator
  `tools/make_fixtures.mjs`, der den Original-PDF-Code der App verwendet.

# Fangauswertung

Windows-Anwendung für den Vorstand des ASV Fröndenberg/Ruhr e.V. Sie liest die PDF-Fanglisten ein,
die Mitglieder mit der Fangliste-App (Web-App in diesem Repository) erzeugen und abgeben, und
wertet sie gemeinsam aus.

## Was die Anwendung auswertet

| Reiter | Inhalt |
|---|---|
| **Übersicht** | Kennzahlen (Listen, Fänge, Entnahmequote, Angeltage, Fänge je Angeltag, Listen ohne Fang) und automatisch formulierte Kernaussagen, z. B. für die Jahreshauptversammlung |
| **Wann** | Fänge je Monat (entnommen/zurück), Fänge je Angeltag je Monat (zeigt, wann trotz Angelns wenig gefangen wurde), Angeltage je Monat, Fänge je Wochentag |
| **Wo** | Fänge je Strecke, Mitglieder mit Fang je Strecke, häufigste Art, Kreuztabelle Fischart × Strecke |
| **Was** | Fänge je Fischart, Entnahmequote, Längen (min/Ø/Median/max), Größenklassen wie auf der Papierliste |
| **Art × Monat** | Kreuztabelle: wann wird welche Art gefangen |
| **Mitglieder** | Fänge und Angeltage je Mitglied; Doppelklick filtert alles auf ein Mitglied |
| **Fangbuch** | Alle Einzelfänge, durchsuchbar und sortierbar |
| **Prüfung** | Auffälligkeiten: ungewöhnliche Längen, entnommene Äschen, „Sonstige“-Arten, abgeschnittene Notizen, Abweichungen zwischen Fangbuch und Übersicht, ersetzte Doppelabgaben, Lesefehler |
| **Dateien** | Geladene Listen und Importprotokoll |

Filter für Jahr, Strecke, Fischart und Mitglied wirken auf alle Reiter. **Excel-Export** speichert
alle Auswertungen als Arbeitsmappe (je Auswertung ein Tabellenblatt).

## Vorschau

Aufgenommen mit den Test-PDFs aus `tests/fixtures` (fiktive Mitglieder).

| | |
|---|---|
| ![Übersicht](docs/screenshots/01_uebersicht.png) | ![Wann](docs/screenshots/02_wann.png) |
| ![Wo](docs/screenshots/03_wo.png) | ![Was](docs/screenshots/04_was.png) |
| ![Art × Monat](docs/screenshots/05_art_x_monat.png) | ![Prüfung](docs/screenshots/08_pruefung.png) |

## Schnellstart

1. `Fangauswertung.exe` starten (Bezug: siehe [docs/INSTALLATION.md](docs/INSTALLATION.md)).
2. **PDFs öffnen …** oder **Ordner einlesen …** wählen oder die PDFs ins Fenster ziehen.
3. Auswertungen ansehen, filtern, bei Bedarf **Excel-Export …**.

Gibt ein Mitglied mehrfach ab, zählt die zuletzt erstellte Liste (Zeitstempel „Erstellt“ im PDF).

## Datenschutz in Kürze

Die Anwendung arbeitet vollständig offline. Fangdaten werden nur im Arbeitsspeicher gehalten und
nur bei einem Excel-Export gespeichert. Die Fanglisten enthalten Namen und Mitgliedsnummern
(personenbezogene Daten). Details: [docs/security/SECURITY_ASSESSMENT.md](docs/security/SECURITY_ASSESSMENT.md).

## Grenzen

- Ausgewertet werden ausschließlich PDFs der Fangliste-App (Layout ab Version 2.1). Eingescannte
  Papierlisten oder fremde PDFs werden mit einer Meldung abgelehnt.
- Angeltage stehen im PDF nur je Monat. Sie lassen sich daher nicht nach Strecke oder Art
  aufschlüsseln; bei aktivem Strecken-/Artfilter wird „Fänge je Angeltag“ nicht berechnet.
- Lange Notizen schneidet die App im PDF ab („…“); die Anwendung weist darauf hin.
- Die Prüfgrenzen für Fischlängen (`fangauswertung/config.py`) sind Erfahrungswerte und sollten vom
  Vorstand bestätigt werden.

## Dokumentation

- [Installation](docs/INSTALLATION.md)
- [Architektur](docs/ARCHITEKTUR.md)
- [Betrieb und Wartung](docs/BETRIEB.md)
- [Sicherheitsbewertung](docs/security/SECURITY_ASSESSMENT.md)
- [Änderungsprotokoll](CHANGELOG.md)

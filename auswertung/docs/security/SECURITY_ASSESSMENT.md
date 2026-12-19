# Sicherheitsbewertung – Fangauswertung 1.1.0

Stand: 19.12.2026 · Bewertet von: Entwicklung (KI-gestützt), **ohne unabhängige Prüfung**.
Grundlage: OWASP ASVS 5.0 (soweit auf eine Offline-Desktop-Anwendung übertragbar), OWASP Top 10,
BSI IT-Grundschutz CON.8 (Software-Entwicklung) und CON.10 (Entwicklung von Webanwendungen – hier
weitgehend nicht anwendbar), DSGVO Art. 25 und 32.

## 1. Anwendungsüberblick

Offline-Desktop-Anwendung für Windows. Sie liest PDF-Fanglisten, die Mitglieder mit der
Fangliste-App erzeugen, wertet sie aus und exportiert optional eine Excel-Datei. Nutzer: einzelne
Vorstandsmitglieder auf ihrem eigenen Rechner. Kein Mehrbenutzerbetrieb, kein Server, kein Netzwerk.

## 2. Architektur und Komponenten

Python 3.13, PySide6 (Qt 6), pdfplumber/pdfminer.six (PDF lesen), reportlab (PDF erzeugen),
Matplotlib (Diagramme), openpyxl (Excel). Verteilung als PyInstaller-„onefile“-EXE, gebaut in GitHub Actions. Details:
[ARCHITEKTUR.md](../ARCHITEKTUR.md).

## 3. Datenklassifizierung

| Daten | Klasse | Ort |
|---|---|---|
| Name, Mitgliedsnummer | personenbezogen (DSGVO Art. 4 Nr. 1) | PDF (Eingang), Arbeitsspeicher, Excel-Export |
| Fangdaten (Datum, Strecke, Art, Länge, Notiz) | personenbeziehbar über das Mitglied; Notiz ist Freitext | wie oben |
| Behördenbericht | aggregiert (Summen je Monat/Art/Klasse/Strecke), ohne Namen/Nummern; Freitext nur aus „Sonstige“-Angaben (max. 40 Zeichen) | vom Nutzer gewählter Speicherort, Versand an Behörde |
| Protokoll | technisch, enthält ggf. Dateipfade | `%LOCALAPPDATA%\ASV\Fangauswertung` |

Schutzbedarf: **normal** (keine besonderen Kategorien nach Art. 9 DSGVO, keine Finanzdaten).

## 4. Authentifizierung und Autorisierung

Keine eigene Anmeldung. Zugriffsschutz erfolgt über das Windows-Benutzerkonto des Rechners.
Bewertung: angemessen für eine lokale Einzelplatzanwendung ohne gespeicherte Daten.

## 5. Externe Schnittstellen

| Schnittstelle | Richtung | Vertrauen |
|---|---|---|
| PDF-Dateien (Datei öffnen, Ordner, Drag & Drop, Kommandozeile) | Eingang | **nicht vertrauenswürdig** (von Mitgliedern per Messenger/E-Mail erhalten) |
| Excel-Datei | Ausgang | wird in Excel geöffnet → Formel-Injection relevant |
| Behördenbericht (PDF + Excel) | Ausgang an Dritte (Fischereibehörde) | darf keine personenbezogenen Daten enthalten |
| Kommandozeile `--bericht` | Eingang (Pfade, Jahr) | lokaler Nutzer, gleiche Rechte wie GUI |
| Zwischenablage (Kernaussagen) | Ausgang | nur aggregierte Texte |
| Netzwerk | – | wird nicht verwendet |

## 6. Secrets-Management

Die Anwendung benötigt und enthält keine Geheimnisse (keine API-Schlüssel, Passwörter, Tokens).
Der Build-Workflow nutzt keine Secrets; `persist-credentials: false` beim Checkout.
`.gitignore` schließt `.env`, Build-Ergebnisse und Excel-Dateien aus. Eine manuelle Durchsicht des
Ordners auf Geheimnisse ergab keine Funde (`grep` nach key/token/password/secret).

## 7. Verschlüsselung

Keine Speicherung, keine Übertragung durch die Anwendung → keine Verschlüsselung implementiert.
Excel-Exporte sind unverschlüsselt; Schutz obliegt dem Ablageort (z. B. BitLocker,
verschlüsselter Vereinsspeicher). Restrisiko siehe Abschnitt 13.

## 8. Protokollierung und Überwachung

Nur technische Fehler (Stufe WARNING und höher) inkl. Stacktrace in eine lokale Logdatei; keine
Fangdaten, keine Namen im Protokoll durch die Anwendung selbst. Dateipfade können Namen enthalten,
wenn Mitglieder ihre Dateien so benennen. Keine zentrale Überwachung (nicht erforderlich).

## 9. Abhängigkeitssicherheit

- Alle Laufzeitpakete inkl. transitiver Abhängigkeiten sind in `requirements.txt` exakt gepinnt.
- `pip-audit -r requirements.txt` am 19.12.2026: **„No known vulnerabilities found“**.
- `pip-audit` läuft in jedem Windows-Build und bricht bei bekannten Schwachstellen ab.
- GitHub-Actions sind auf Commit-SHAs gepinnt; Workflow-Rechte `contents: read`.
- Hashes (`--require-hashes`) werden noch nicht erzwungen → Restrisiko Lieferkette (niedrig).

## 10. OWASP-/ASVS-Bewertung

| Nr. | Anforderung | Umsetzung | Ergebnis |
|---|---|---|---|
| V1 | Eingabevalidierung für Dateien: Typprüfung (`%PDF-`), Größenlimit 15 MB, Seitenlimit 200 | `parser._read_lines` | **PASS** (Tests `test_rejects_non_pdf`, `test_rejects_oversized_file`) |
| V1 | Robustheit gegen beschädigte PDFs, kontrollierte Fehlermeldung | Fehler werden als `ParseError` gemeldet, Import läuft weiter | **PASS** (`test_rejects_corrupt_pdf`, GUI-Test mit defekter Datei) |
| V1 | Fremde PDFs werden abgelehnt (Formatprüfung über Kopfzeile) | `parse_pdf` | **PASS** (`test_rejects_foreign_pdf`) |
| V1 | Strukturprüfung der gelesenen Werte (Datum, Länge, Verbleib, Gegenprüfung Übersicht/Angeltage) | `_parse_catch_log`, `_validate` | **PASS** (Parser-Tests) |
| V1/A03 | Ausgabe-Kodierung Excel: Formel-Injection (`= + - @`, Steuerzeichen) entschärft | `export.safe_cell` | **PASS** (`test_safe_cell_neutralises_formulas`, `test_export_contains_sheets_and_safe_notes`) |
| V1/A03 | Ausgabe in der Oberfläche: Texte aus PDFs werden in Tabellen als reiner Text dargestellt | `QTableWidgetItem` (kein Rich-Text) | **PASS** (Code-Review) |
| V1/A03 | Kernaussagen werden als Rich-Text angezeigt; enthalten Namen von Arten/Strecken aus dem PDF | `QLabel` mit HTML | **FAIL → behoben**, siehe Abschnitt 12 Nr. 1 |
| V5 | Dateizugriff nur auf vom Nutzer gewählte Dateien; Export-Endung erzwungen (`.xlsx`) | `export_xlsx` | **PASS** |
| V7 | Fehlerbehandlung ohne Datenpreisgabe; globale Fehlerbehandlung mit Hinweis auf Log | `__main__.excepthook` | **PASS** (Code-Review) |
| V8 | Datenminimierung: keine Persistenz der Fangdaten | Arbeitsspeicher only | **PASS** (Code-Review) |
| V10 | Kein Ausführen von Inhalten aus PDFs (JavaScript, Formulare, Anhänge werden nicht verarbeitet) | pdfplumber liest nur Text | **PASS** (Code-Review) |
| V12 | Kein Netzwerkzugriff | keine Netzwerkbibliothek im Code | **PASS** (Code-Review; nicht per Netzwerk-Mitschnitt geprüft) |
| V14 | Abhängigkeiten gepinnt und auf Schwachstellen geprüft (inkl. neu reportlab 5.1.3) | `requirements.txt`, `pip-audit` | **PASS** |
| V8 | Behördenbericht enthält keine Namen/Mitgliedsnummern | eigenes Datenmodell nur mit Summen | **PASS** (`test_pdf_contains_aggregates_but_no_personal_data`, `test_xlsx_contains_detail_and_no_personal_data`) |
| V1/A03 | Ausgabe-Kodierung im Bericht-PDF: Freitext in Absätzen wird maskiert, Tabellenzellen werden wörtlich gezeichnet | `render_pdf` | **PASS** (`test_pdf_escapes_markup_from_notes`) |
| V1/A03 | Formel-Injection im Bericht-Excel | `add_sheet`/`safe_cell` | **PASS** (gleiche Funktion wie Vorstandsexport) |
| V7 | Kommandozeile: definierte Rückgabecodes, kein Absturz bei defekten Dateien oder Schreibfehlern | `run_report_cli` | **PASS** (`test_cli_*`) |
| V14 | Code-Signatur der EXE | nicht vorhanden | **FAIL** (Restrisiko, Abschnitt 13) |
| – | Authentifizierung, Sitzungen, Zugriffskontrolle, Kryptografie, API | nicht vorhanden | **NOT APPLICABLE** |
| A10 | SSRF | keine Netzwerkfunktion | **NOT APPLICABLE** |
| – | Fuzzing des PDF-Parsers mit großen Mengen manipulierter Dateien | nicht durchgeführt | **NOT TESTED** |
| – | Lauf der EXE unter Windows | automatische Startprobe im Workflow (Prozess läuft nach 20 s noch) | **PASS** (nur Start geprüft; Bedienung manuell NOT TESTED) |

## 11. Bedrohungsmodell (STRIDE)

**Werte:** personenbezogene Mitglieds- und Fangdaten; Integrität der Auswertung (Entscheidungen
des Vorstands, z. B. Besatz); Rechner des Vorstandsmitglieds.
**Einstiegspunkte:** PDF-Dateien, geöffnete Excel-Datei, verteilte EXE.
**Vertrauensgrenzen:** Mitglied → Vorstand (PDF per Messenger/E-Mail); GitHub Actions → Nutzer (EXE).
**Akteure:** unbedachtes Mitglied (Fehleingaben), böswilliges Mitglied oder Dritter (manipulierte
PDF), Angreifer auf der Lieferkette.

| STRIDE | Szenario | Maßnahme | Rest |
|---|---|---|---|
| Spoofing | PDF unter fremdem Namen/Mitgliedsnr. | Nicht technisch verhinderbar; Importprotokoll zeigt Ersetzungen; Abgleich mit Absender | mittel |
| Tampering | Manipulierte Fangzahlen im PDF (PDF ist nicht signiert) | Gegenprüfung Fangbuch ↔ Übersicht ↔ Angeltage, Plausibilitätsgrenzen | mittel |
| Tampering | Manipulierte EXE | Build nur über GitHub Actions, SHA-256-Prüfsumme | mittel (keine Signatur) |
| Repudiation | Mitglied bestreitet Angaben | Quelldatei je Liste in „Dateien“/„Mitglieder“ sichtbar | niedrig |
| Information Disclosure | Excel-Export gelangt an Unbefugte | Export nur auf Anforderung; Hinweis in Doku | mittel (organisatorisch) |
| Denial of Service | Riesige/verschachtelte PDF blockiert die Anwendung | Größen- und Seitenlimit, Hintergrund-Thread, Abbrechen möglich | niedrig |
| Elevation of Privilege | Parser-Schwachstelle in pdfminer/pypdfium2 | Gepinnte, geprüfte Versionen; keine Ausführung von PDF-Inhalten; läuft mit Nutzerrechten | niedrig |
| Tampering | Formel-Injection über Notizfeld in Excel | `safe_cell` | niedrig |

## 12. Gefundene Schwachstellen

| Nr. | Befund | Schwere | Status |
|---|---|---|---|
| 2 | Beim Behördenbericht wurden Tabellenzellen HTML-maskiert, obwohl reportlab sie wörtlich zeichnet; Sonderzeichen in „Sonstige“-Angaben erschienen verfälscht (`&amp;lt;`). Kein Sicherheitsrisiko, aber falsche Ausgabe. | niedrig | **behoben** vor Veröffentlichung; Regressionstest `test_pdf_escapes_markup_from_notes` |
| 3 | Kommandozeilen-Bericht brach mit unbehandelter Ausnahme ab, wenn der Zielordner fehlte. | niedrig | **behoben**: Ordner wird angelegt, Schreibfehler → Rückgabecode 3; Test `test_cli_report_write_error` |
| 1 | Kernaussagen wurden als HTML in einem `QLabel` angezeigt; Text aus PDFs (z. B. Notiz einer „Sonstige“-Art) konnte HTML-Formatierung einschleusen (keine Codeausführung möglich, nur Darstellung). | niedrig | **behoben**: Texte werden vor der Anzeige HTML-maskiert (`html.escape`); Regressionstest `test_findings_are_html_escaped` |

Keine kritischen oder hohen Befunde.

## 13. Risikobewertung und Restrisiken

| Risiko | Bewertung | Maßnahme / Akzeptanz |
|---|---|---|
| Unsignierte EXE (SmartScreen-Warnung, Manipulation schwer erkennbar) | mittel | Prüfsumme veröffentlichen; Code-Signatur-Zertifikat prüfen, falls weiter verteilt. **Risikoakzeptanz durch Vorstand erforderlich.** |
| Unverschlüsselte Excel-Exporte mit personenbezogenen Daten | mittel | Organisatorisch: Ablage nur auf geschützten Geräten, Löschung nach Zweckerfüllung |
| Manipulierbare PDFs (keine Signatur durch die App) | mittel | Fachliche Plausibilisierung; Rückfrage bei Mitglied |
| Layoutänderung der App führt zu Fehlinterpretation | niedrig | Tests mit erzeugten PDFs, Gegenprüfungen melden Abweichungen |
| PDF-Parser nicht gefuzzt | niedrig | Limits, Fehlerisolierung je Datei |
| Keine erzwungenen Paket-Hashes im Build | niedrig | Gepinnte Versionen, pip-audit |
| Rückschluss auf Einzelpersonen aus Summen (z. B. eine Art nur von einem Mitglied gemeldet, „Sonstige“-Freitext) | niedrig | Bericht enthält keine Kennungen; Freitext vor Versand prüfen (Doku BETRIEB.md). Übermittlung aggregierter Fangzahlen an die Behörde ist fachlich vorgesehen. |
| Fachliche Richtigkeit des Berichtsformats gegenüber Behördenvorgaben | mittel | Nicht technisch prüfbar; Aufbau und Größenklassen mit der Behörde abstimmen |

## 14. DSGVO

- **Anwendbar:** Ja – Verarbeitung von Namen und Mitgliedsnummern durch den Verein
  (Verantwortlicher: Vorstand des ASV). Rechtsgrundlage voraussichtlich Art. 6 Abs. 1 lit. b/f
  (Mitgliedschaft, Pflicht zur Fangmeldung nach Vereinssatzung bzw. Fischereirecht) – **vom Verein
  zu prüfen und im Verzeichnis der Verarbeitungstätigkeiten zu dokumentieren**.
- **Art. 25 (Privacy by Design/Default):** offline, keine Persistenz, keine Telemetrie, Export nur
  auf Anforderung, Protokoll ohne Fangdaten → umgesetzt.
- **Art. 32 (TOM):** Zugriffsschutz über Windows-Konto, Integritätsprüfungen der Eingaben,
  gepinnte Abhängigkeiten → technische Maßnahmen umgesetzt; Verschlüsselung der Exporte und
  Löschfristen sind organisatorisch festzulegen.
- **Übermittlung an die Behörde (Art. 5 Abs. 1 lit. c, Datenminimierung):** Der Behördenbericht
  enthält nur aggregierte Zahlen ohne Personenbezug → umgesetzt und getestet.
- Eine Rechtskonformität wird hiermit **nicht** bestätigt.

## 15. Deutsche und EU-Regulierung

| Regelung | Anwendbarkeit |
|---|---|
| NIS2 / NIS2UmsuCG | **nicht anwendbar** – Angelverein ist keine wichtige/besonders wichtige Einrichtung |
| EU Cyber Resilience Act | voraussichtlich **nicht anwendbar** – keine Bereitstellung auf dem Markt im Rahmen einer Geschäftstätigkeit (vereinsinterne, unentgeltliche Nutzung). Bei Weitergabe an andere Vereine neu bewerten. |
| BDSG | ergänzend zur DSGVO anwendbar (z. B. Datenschutzbeauftragter erst ab 20 Personen ständiger Verarbeitung – voraussichtlich nicht erforderlich) |
| Landesfischereirecht NRW | fachlicher Hintergrund der Fangmeldung; keine IT-Sicherheitsanforderungen |

## 16. Testnachweise

Ausgeführt am 19.12.2026 unter Linux (Python 3.13.18):

| Prüfung | Ergebnis |
|---|---|
| `pytest` (Unit, Integration, Sicherheit, GUI offscreen, Kommandozeile) | **48 bestanden**, 0 fehlgeschlagen |
| Testabdeckung (`pytest --cov`) | 91 % gesamt; parser 91 %, analysis 99 %, export 100 %, authority_report 99 %, GUI 86 %, `__main__` 52 % (Start der Oberfläche nur per Startprobe geprüft) |
| `ruff check` (inkl. Bandit-Regeln `S`) | keine Befunde |
| `pip-audit -r requirements.txt` | keine bekannten Schwachstellen |
| PyInstaller-Build (Linux) + 25-s-Startprobe mit Beispiel-PDF | erfolgreich, kein Absturz |
| Gebündelte Linux-Datei: `--bericht 2027 …` mit Test-PDFs | erfolgreich (PDF + Excel erzeugt, Rückgabe 0) |
| Windows-Build 1.0.0 (GitHub Actions, Lauf 50458461270): ruff, pytest, pip-audit, PyInstaller, 20-s-Startprobe der EXE | **erfolgreich** |
| Windows-Build 1.1.0 (GitHub Actions, Lauf 50493182031): ruff, pytest, pip-audit, PyInstaller, Startprobe, `--bericht` aus der EXE erzeugt PDF + Excel | **erfolgreich** |
| Manuelle Bedienung unter Windows | **NOT TESTED** |

## 17. Freigabeempfehlung

**Freigabe für den Testbetrieb** durch Vorstandsmitglieder mit den Beispiel- bzw. echten PDFs:
empfohlen (Windows-Build und Startprobe in GitHub Actions erfolgreich).

**Produktivfreigabe:** noch **nicht** empfohlen. Voraussetzungen:
1. manueller Test unter Windows durch den Vorstand,
2. Abstimmung des Berichtsformats mit der zuständigen Fischereibehörde,
3. fachliche Bestätigung der Prüfgrenzen in `config.py` durch den Vorstand,
4. dokumentierte Risikoakzeptanz für die unsignierte EXE und die Handhabung der Excel-Exporte,
5. Freigabe durch einen Menschen (Vorstand).

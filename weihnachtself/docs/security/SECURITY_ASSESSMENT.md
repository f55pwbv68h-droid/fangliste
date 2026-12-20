# Sicherheits-, Rechte- und Risikobewertung

Stand: 2026-12-20 · Version 1.0.0

## 1. Überblick
Statisches digitales Kinderbuch (EPUB 3, PDF, Cover-JPG), erzeugt durch ein lokales
Python-Build-Skript. Keine Server, kein Login, keine Nutzerdaten, kein JavaScript im E-Book.

## 2. Komponenten und Schnittstellen
- `build.py` (lokal, offline), Abhängigkeiten: Pillow, reportlab (nur Build-Zeit)
- Externe Quellen (einmalig beim Erstellen): Gamma (Bildgenerierung), GitHub-Release der Schrift Andika
- Ausgabe wird manuell bei Amazon KDP hochgeladen

## 3. Datenklassifizierung
| Daten | Klasse |
|---|---|
| Buchtext, Bilder | öffentlich (nach Veröffentlichung) |
| Impressumsdaten (Name, Anschrift, E-Mail) | personenbezogen, werden bewusst veröffentlicht |
Keine weiteren personenbezogenen Daten. Die Figuren sind frei erfunden.

## 4. Bewertung der Anforderungen
| Anforderung | Ergebnis | Nachweis |
|---|---|---|
| Keine Secrets im Repository | PASS | keine Schlüssel/Token im Code (manuelle Prüfung) |
| E-Book ohne aktive Inhalte (Skripte, externe Ressourcen) | PASS | EPUBCheck 5.2.1: 0 Fehler; nur lokale Ressourcen |
| EPUB formal gültig | PASS | EPUBCheck 5.2.1, 0 fatals / 0 errors / 0 warnings |
| Keine geschützten Figuren/Namen | PASS | Test `test_no_protected_names`; siehe Abschnitt 5 |
| Schriftlizenz zulässig | PASS | Andika, SIL OFL 1.1 (kommerzielle Nutzung und Einbettung erlaubt), `fonts/OFL.txt` |
| Nutzungsrechte an KI-Bildern (Gamma) | NOT TESTED | Gamma-Nutzungsbedingungen für den Free-Plan vor Verkauf selbst prüfen |
| Impressum vollständig | FAIL (offen) | Platzhalter in `story.py`; der Build warnt, solange sie da sind |
| Authentifizierung/Autorisierung, Sessions | NOT APPLICABLE | keine Anwendung mit Nutzern |
| OWASP Top 10 / ASVS | NOT APPLICABLE | keine Web-Anwendung; nur statische Dateien |
| Abhängigkeiten auf bekannte Schwachstellen | NOT TESTED | kein `pip-audit` ausgeführt; Build-Abhängigkeiten laufen nur lokal |

## 5. Urheber- und Markenrecht
- **„Rudolph the Red-Nosed Reindeer“** (Name und Figur) ist in den USA urheber- und
  markenrechtlich geschützt (Character Arts / The Rudolph Company). Gewünscht war ein Buch
  *ohne* geschützte Inhalte. Deshalb heißt das Rentier **Lumo**. Eine leuchtende rote Nase
  allein ist ein allgemeines Motiv. Risiko: gering. Wer den Namen „Rudolf“ verwendet, erhöht
  das Risiko einer Sperre bei Amazon.
- Konzept „Elf on the Shelf“ (Marke) bewusst **nicht** verwendet: kein Elf, der auf einem
  Regal sitzt und dem Weihnachtsmann berichtet. Wichtel, Elfentür und Weihnachtsschabernack
  sind allgemeines Brauchtum.
- Rein KI-generierte Bilder sind in der EU in der Regel **nicht urheberrechtlich geschützt**.
  Dritte könnten sie also kopieren. Der Text ist geschützt.

## 6. Regulatorik
- **DSGVO:** nur Impressumsdaten (Art. 6 Abs. 1 lit. c, gesetzliche Pflicht beim Druck). Gering.
- **EU-KI-Verordnung, Art. 50:** Transparenzpflichten betreffen v. a. Deepfakes und Texte zu
  Themen von öffentlichem Interesse. Fiktionale Kunstwerke sind weitgehend ausgenommen. Der
  freiwillige KI-Hinweis im Impressum ist umgesetzt. Bei KDP muss KI-Einsatz angegeben werden.
- **NIS2, Cyber Resilience Act:** nicht anwendbar (kein Produkt mit digitalen Elementen
  im Sinne des CRA, keine kritische Infrastruktur).

## 7. Restrisiken
| Risiko | Bewertung | Maßnahme |
|---|---|---|
| Gamma-Lizenzbedingungen lassen kommerzielle Nutzung im Free-Plan nicht zu | mittel, ungeprüft | AGB prüfen, ggf. Plan wechseln |
| Fehlendes oder falsches Impressum (Abmahnung) | mittel | Platzhalter ersetzen |
| KI-Bilder können von Dritten kopiert werden | gering | akzeptieren |
| Abweichungen von KI-Bildern zum Text (Details) | gering | Bilder geprüft; Figuren einheitlich |

## 8. Testnachweise
- `python3 -m pytest -q` → 40 passed (2026-12-20)
- EPUBCheck 5.2.1 → 0 fatals / 0 errors / 0 warnings (2026-12-20)
- Sichtprüfung aller 36 PDF-Seiten als Vorschau-Raster

## 9. Freigabeempfehlung
**Noch nicht veröffentlichungsreif.** Vor dem Upload: Platzhalter ersetzen, Gamma-Lizenz
prüfen, Korrektur lesen, Kindle-Previewer-Prüfung. Die Freigabe erfolgt durch dich.

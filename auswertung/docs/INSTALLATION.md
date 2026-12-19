# Installation

## Variante A: fertige Windows-Datei (empfohlen)

Die Datei `Fangauswertung.exe` wird bei jeder Änderung im Ordner `auswertung/` automatisch von
GitHub Actions gebaut (Workflow „Fangauswertung Windows-Build“).

1. Auf GitHub im Repository **Actions** › **Fangauswertung Windows-Build** öffnen.
2. Den neuesten erfolgreichen Lauf (grüner Haken) wählen.
3. Unten unter **Artifacts** „Fangauswertung-Windows“ herunterladen und das ZIP entpacken.
4. Optional: Prüfsumme vergleichen – PowerShell:
   `Get-FileHash .\Fangauswertung.exe -Algorithm SHA256` muss mit `SHA256.txt` übereinstimmen.
5. `Fangauswertung.exe` per Doppelklick starten. Eine Installation ist nicht nötig.

**Windows-SmartScreen:** Die Datei ist nicht digital signiert. Beim ersten Start erscheint daher
„Der Computer wurde durch Windows geschützt“. Über **Weitere Informationen** › **Trotzdem ausführen**
starten. Der erste Start dauert einige Sekunden, weil die Datei sich entpackt.

Artefakte werden von GitHub nach 30 Tagen gelöscht; bei Bedarf den Workflow über
**Run workflow** erneut starten.

## Variante B: aus dem Quellcode (Python)

1. Python 3.11 oder neuer von python.org installieren (Haken bei „Add python.exe to PATH“).
2. Den Ordner `auswertung` auf den Rechner kopieren.
3. `start_windows.bat` doppelklicken. Beim ersten Start wird eine virtuelle Umgebung `.venv`
   angelegt und die gepinnten Pakete aus `requirements.txt` werden installiert (Internet nötig).

## Selbst bauen

```bat
cd auswertung
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m pytest
.venv\Scripts\python -m PyInstaller --clean --noconfirm fangauswertung.spec
```

Ergebnis: `dist\Fangauswertung.exe`.

## Systemvoraussetzungen

- Windows 10 oder 11 (64 Bit)
- ca. 300 MB freier Speicher (entpackte Laufzeitdateien im Temp-Ordner)
- Keine Internetverbindung im Betrieb nötig

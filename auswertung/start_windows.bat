@echo off
rem Startet die Fangauswertung aus dem Quellcode (Alternative zur fertigen .exe).
rem Voraussetzung: Python 3.11 oder neuer (python.org, Haken bei "Add python.exe to PATH").
setlocal
cd /d "%~dp0"
where py >nul 2>nul && (set PY=py -3) || (set PY=python)
if not exist .venv\Scripts\python.exe (
  echo Richte einmalig die Umgebung ein ...
  %PY% -m venv .venv || goto :fehler
  .venv\Scripts\python.exe -m pip install --disable-pip-version-check -q -r requirements.txt || goto :fehler
)
start "" .venv\Scripts\pythonw.exe -m fangauswertung %*
exit /b 0
:fehler
echo Einrichtung fehlgeschlagen. Ist Python installiert? Siehe docs\INSTALLATION.md
pause
exit /b 1

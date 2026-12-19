# PyInstaller-Spezifikation: erzeugt dist/Fangauswertung.exe (eine Datei, ohne Konsole).
# Aufruf: pyinstaller --clean --noconfirm fangauswertung.spec
from PyInstaller.utils.hooks import collect_data_files

a = Analysis(
    ["run_app.py"],
    pathex=["."],
    datas=collect_data_files("pdfminer"),
    hiddenimports=["matplotlib.backends.backend_qtagg"],
    excludes=["tkinter", "PyQt5", "PyQt6", "PySide2", "IPython", "pytest"],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="Fangauswertung",
    console=False,
    upx=False,
    icon="assets/app.ico",
    version="version_info.txt",
)

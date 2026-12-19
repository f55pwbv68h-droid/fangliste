"""Startpunkt: python -m fangauswertung [PDF-Dateien ...]"""

from __future__ import annotations

import logging
import sys
from pathlib import Path


def _setup_logging() -> Path | None:
    from PySide6.QtCore import QStandardPaths

    base = QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation)
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    log_file = None
    if base:
        log_dir = Path(base)
        try:
            log_dir.mkdir(parents=True, exist_ok=True)
            log_file = log_dir / "fangauswertung.log"
            handlers.append(logging.FileHandler(log_file, encoding="utf-8"))
        except OSError:
            log_file = None
    # Protokolliert nur technische Fehler, keine Fangdaten.
    logging.basicConfig(level=logging.WARNING, handlers=handlers,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    return log_file


STYLE = """
QWidget { font-size: 10pt; }
#tile { background: #ffffff; border: 1px solid #d9d9d9; border-radius: 8px; }
#tileValue { font-size: 20pt; font-weight: 600; color: #1F5C63; }
#tileCaption { color: #595959; }
#sectionHead { font-size: 12pt; font-weight: 600; color: #1F5C63; margin-top: 8px; }
QToolBar { spacing: 6px; padding: 4px; }
"""


def run_report_cli(args: list[str]) -> int:
    """Ohne Oberfläche: --bericht JAHR ZIEL.pdf PDF-ODER-ORDNER ... → Behördenbericht (PDF + Excel).

    Rückgabe 0 = erstellt, 1 = keine Daten für das Jahr, 2 = falscher Aufruf, 3 = Schreibfehler.
    """
    from . import analysis, authority_report
    from .models import ParseError
    from .parser import parse_pdf

    if len(args) < 3 or not args[0].isdigit():
        print("Aufruf: Fangauswertung --bericht JAHR ZIEL.pdf PDF-oder-Ordner ...", file=sys.stderr)
        return 2
    year, target, sources = int(args[0]), Path(args[1]), [Path(p) for p in args[2:]]
    files: list[Path] = []
    for src in sources:
        files += sorted(p for p in src.rglob("*.pdf")) if src.is_dir() else [src]
    ds = analysis.Dataset()
    for f in files:
        try:
            ds.add(parse_pdf(f))
        except ParseError as exc:
            print(f"{f.name}: {exc}", file=sys.stderr)
    try:
        report = authority_report.build_report(ds, year)
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 1
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        pdf = authority_report.render_pdf(report, target)
        xlsx = authority_report.render_xlsx(report, pdf.with_suffix(".xlsx"))
    except OSError as exc:
        print(f"Bericht konnte nicht gespeichert werden: {exc.strerror}", file=sys.stderr)
        return 3
    print(f"Erstellt: {pdf} und {xlsx}")
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv if argv is None else argv
    if len(argv) > 1 and argv[1] == "--bericht":
        return run_report_cli(argv[2:])
    from PySide6.QtWidgets import QApplication, QMessageBox

    from . import config
    from .gui.main_window import MainWindow

    app = QApplication(argv)
    app.setApplicationName(config.APP_NAME)
    app.setOrganizationName("ASV")
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    log_file = _setup_logging()

    def excepthook(exc_type, exc, tb):
        logging.getLogger("fangauswertung").error("Unbehandelter Fehler", exc_info=(exc_type, exc, tb))
        QMessageBox.critical(None, config.APP_NAME,
                             "Ein unerwarteter Fehler ist aufgetreten." +
                             (f"\nDetails stehen in:\n{log_file}" if log_file else ""))

    sys.excepthook = excepthook
    window = MainWindow()
    window.show()
    files = [Path(p) for p in argv[1:] if p.lower().endswith(".pdf")]
    if files:
        window.import_paths(files)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())

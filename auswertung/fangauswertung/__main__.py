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


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv if argv is None else argv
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

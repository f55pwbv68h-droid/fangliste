"""Rauchtest der Oberfläche ohne Bildschirm (offscreen)."""

import os
import time

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets", exc_type=ImportError)


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


def test_main_window_imports_and_filters(app, fixtures, tmp_path, monkeypatch):
    from fangauswertung.gui import main_window
    from fangauswertung.gui.main_window import MainWindow

    # Fehlerdialog beim Import nicht modal anzeigen
    monkeypatch.setattr(main_window.QMessageBox, "warning", lambda *a, **k: None)

    w = MainWindow()
    bad = tmp_path / "kaputt.pdf"
    bad.write_text("kein pdf")
    w.import_paths([*sorted(fixtures.glob("*.pdf")), bad])
    deadline = time.monotonic() + 60
    while w._thread is not None and time.monotonic() < deadline:
        app.processEvents()
        time.sleep(0.02)
    assert w._thread is None
    assert w._import_counts == {"neu": 4, "ersetzt": 0, "ignoriert": 0, "fehler": 1}
    assert w.lst_files.count() == 4
    assert w.tiles["catches"].value.text() == "85"
    assert w.tbl_log.rowCount() == 85
    w.cb_stretch.setCurrentIndex(w.cb_stretch.findData("Langschede"))
    assert w.tbl_log.rowCount() == sum(1 for c in w.view.catches)
    assert w.tiles["cpd"].value.text() == "–"
    w.search.setText("Blauwal")
    assert w.tbl_log.rowCount() == 1
    w.reset_filters()
    w.search.setText("")
    assert w.tbl_log.rowCount() == 85
    w._member_clicked(0, 0)
    assert w.current_filter().member_key is not None
    w.close()


def test_findings_are_html_escaped(app):
    """Regression: Notizen aus PDFs dürfen keine HTML-Formatierung in die Kernaussagen einschleusen."""
    from fangauswertung.gui.main_window import MainWindow

    from .conftest import make_list

    w = MainWindow()
    w.dataset.add(make_list("1", [("2027-03-01", "Langschede", "Sonstige", 99, False, "<b>X</b><img src=x>")]))
    w.refresh(rebuild_filters=True)
    text = w.findings.text()
    assert "<b>X</b>" not in text and "&lt;b&gt;X&lt;/b&gt;" in text
    w.close()


def test_authority_report_action_writes_pdf_and_xlsx(app, tmp_path, monkeypatch):
    from fangauswertung.gui import main_window
    from fangauswertung.gui.main_window import MainWindow

    from .conftest import make_list

    w = MainWindow()
    w.dataset.add(make_list("1", [("2027-03-01", "Langschede", "Aal", 50, True)]))
    w.refresh(rebuild_filters=True)
    target = tmp_path / "bericht.pdf"
    monkeypatch.setattr(main_window.QFileDialog, "getSaveFileName", lambda *a, **k: (str(target), ""))
    monkeypatch.setattr(main_window.QMessageBox, "information", lambda *a, **k: None)
    w.export_authority_report()
    assert target.exists() and target.with_suffix(".xlsx").exists()
    w.close()

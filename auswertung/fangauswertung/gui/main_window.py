"""Hauptfenster: Import, Filter und Auswertungs-Reiter."""

from __future__ import annotations

import html
import logging
from pathlib import Path

from PySide6.QtCore import QObject, Qt, QThread, Signal
from PySide6.QtGui import QAction, QGuiApplication, QKeySequence
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTabWidget,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from .. import __version__, authority_report, config
from .. import analysis as a
from ..export import export_xlsx
from ..models import FishingList, ParseError
from ..parser import parse_pdf
from .charts import COLOR_RELEASED, COLOR_TAKEN, ChartCanvas
from .tables import fill_table, make_table

log = logging.getLogger(__name__)
ALL = "Alle"


# ---------------------------------------------------------------------------
# Import im Hintergrund, damit die Oberfläche bedienbar bleibt
# ---------------------------------------------------------------------------

class ImportWorker(QObject):
    parsed = Signal(object)          # FishingList
    failed = Signal(str, str)        # Dateiname, Fehlermeldung
    progress = Signal(int)
    finished = Signal()

    def __init__(self, paths: list[Path]):
        super().__init__()
        self.paths = paths
        self._cancel = False

    def cancel(self) -> None:
        self._cancel = True

    def run(self) -> None:
        for i, path in enumerate(self.paths):
            if self._cancel:
                break
            try:
                self.parsed.emit(parse_pdf(path))
            except ParseError as exc:
                self.failed.emit(path.name, str(exc))
            except Exception:  # noqa: BLE001 - eine defekte Datei darf den Import nicht abbrechen
                log.exception("Import fehlgeschlagen: %s", path)
                self.failed.emit(path.name, "Unerwarteter Fehler beim Lesen.")
            self.progress.emit(i + 1)
        self.finished.emit()


# ---------------------------------------------------------------------------
# Bausteine
# ---------------------------------------------------------------------------

def _scroll(widget: QWidget) -> QScrollArea:
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setFrameShape(QFrame.NoFrame)
    area.setWidget(widget)
    return area


def _note(text: str) -> QLabel:
    lbl = QLabel(text)
    lbl.setWordWrap(True)
    lbl.setStyleSheet("color:#595959;")
    return lbl


class KpiTile(QFrame):
    def __init__(self, title: str):
        super().__init__()
        self.setObjectName("tile")
        lay = QVBoxLayout(self)
        self.value = QLabel("–")
        self.value.setObjectName("tileValue")
        self.caption = QLabel(title)
        self.caption.setObjectName("tileCaption")
        lay.addWidget(self.value)
        lay.addWidget(self.caption)

    def set(self, value: str) -> None:
        self.value.setText(value)


def _pct(v: float | None) -> str:
    return "–" if v is None else f"{v * 100:.0f} %"


# ---------------------------------------------------------------------------
# Hauptfenster
# ---------------------------------------------------------------------------

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.dataset = a.Dataset()
        self.errors: list[str] = []
        self._thread: QThread | None = None
        self._import_counts = {"neu": 0, "ersetzt": 0, "ignoriert": 0, "fehler": 0}
        self.setWindowTitle(f"{config.APP_NAME} {__version__} – Fanglisten auswerten")
        self.resize(1280, 860)
        self.setAcceptDrops(True)
        self._build_toolbar()
        self._build_filters()
        self._build_tabs()
        central = QWidget()
        lay = QVBoxLayout(central)
        lay.addWidget(self.filter_bar)
        lay.addWidget(self.tabs)
        self.setCentralWidget(central)
        self.statusBar().showMessage("PDF-Fanglisten über „PDFs öffnen“ oder per Drag & Drop hinzufügen.")
        self.refresh()

    # -- Aufbau -------------------------------------------------------------
    def _build_toolbar(self) -> None:
        tb = QToolBar("Aktionen")
        tb.setMovable(False)
        tb.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.addToolBar(tb)
        actions = [
            ("PDFs öffnen …", QKeySequence.Open, self.open_files),
            ("Ordner einlesen …", None, self.open_folder),
            ("Excel-Export …", QKeySequence.Save, self.export_excel),
            ("Behördenbericht …", None, self.export_authority_report),
            ("Kernaussagen kopieren", None, self.copy_findings),
            ("Alle entfernen", None, self.clear_all),
            ("Hilfe", QKeySequence.HelpContents, self.show_help),
        ]
        for text, shortcut, slot in actions:
            act = QAction(text, self)
            if shortcut:
                act.setShortcut(shortcut)
            act.triggered.connect(slot)
            tb.addAction(act)

    def _build_filters(self) -> None:
        self.filter_bar = QWidget()
        lay = QHBoxLayout(self.filter_bar)
        lay.setContentsMargins(0, 0, 0, 0)
        self.cb_year, self.cb_stretch, self.cb_species, self.cb_member = (QComboBox() for _ in range(4))
        for label, cb, width in (("Jahr", self.cb_year, 80), ("Strecke", self.cb_stretch, 180),
                                 ("Fischart", self.cb_species, 150), ("Mitglied", self.cb_member, 220)):
            lay.addWidget(QLabel(label))
            cb.setMinimumWidth(width)
            cb.currentIndexChanged.connect(self._filter_changed)
            lay.addWidget(cb)
        reset = QPushButton("Filter zurücksetzen")
        reset.clicked.connect(self.reset_filters)
        lay.addWidget(reset)
        lay.addStretch()
        self._updating_filters = False

    def _build_tabs(self) -> None:
        self.tabs = QTabWidget()
        self.tabs.addTab(self._tab_overview(), "Übersicht")
        self.tabs.addTab(self._tab_time(), "Wann")
        self.tabs.addTab(self._tab_stretch(), "Wo")
        self.tabs.addTab(self._tab_species(), "Was")
        self.tabs.addTab(self._tab_matrix(), "Art × Monat")
        self.tabs.addTab(self._tab_members(), "Mitglieder")
        self.tabs.addTab(self._tab_log(), "Fangbuch")
        self.tabs.addTab(self._tab_checks(), "Prüfung")
        self.tabs.addTab(self._tab_files(), "Dateien")

    def _tab_overview(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        grid = QGridLayout()
        self.tiles: dict[str, KpiTile] = {}
        names = [("lists", "Fanglisten"), ("catches", "Fänge gesamt"), ("taken", "entnommen"),
                 ("released", "zurückgesetzt"), ("take_rate", "Entnahmequote"), ("days", "Angeltage"),
                 ("success", "erfolgreiche Angeltage"), ("cpd", "Fänge je Angeltag"),
                 ("nocatch", "Listen ohne Fang"), ("species", "Fischarten")]
        for i, (key, title) in enumerate(names):
            self.tiles[key] = KpiTile(title)
            grid.addWidget(self.tiles[key], i // 5, i % 5)
        lay.addLayout(grid)
        head = QLabel("Kernaussagen")
        head.setObjectName("sectionHead")
        lay.addWidget(head)
        self.findings = QLabel()
        self.findings.setWordWrap(True)
        self.findings.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.findings.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        lay.addWidget(self.findings)
        self.chart_overview = ChartCanvas(height=3.0)
        lay.addWidget(self.chart_overview)
        lay.addStretch()
        return _scroll(w)

    def _tab_time(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        self.time_note = _note("")
        lay.addWidget(self.time_note)
        row = QHBoxLayout()
        self.chart_month = ChartCanvas()
        self.chart_cpd = ChartCanvas()
        row.addWidget(self.chart_month)
        row.addWidget(self.chart_cpd)
        lay.addLayout(row)
        row2 = QHBoxLayout()
        self.chart_days = ChartCanvas()
        self.chart_weekday = ChartCanvas()
        row2.addWidget(self.chart_days)
        row2.addWidget(self.chart_weekday)
        lay.addLayout(row2)
        self.tbl_month = make_table()
        self.tbl_month.setMinimumHeight(330)
        lay.addWidget(self.tbl_month)
        self.tbl_weekday = make_table()
        self.tbl_weekday.setMinimumHeight(240)
        lay.addWidget(self.tbl_weekday)
        return _scroll(w)

    def _tab_stretch(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        self.chart_stretch = ChartCanvas(height=3.0)
        lay.addWidget(self.chart_stretch)
        self.tbl_stretch = make_table()
        self.tbl_stretch.setMinimumHeight(220)
        lay.addWidget(self.tbl_stretch)
        lbl = QLabel("Fänge je Fischart und Strecke")
        lbl.setObjectName("sectionHead")
        lay.addWidget(lbl)
        self.tbl_species_stretch = make_table()
        self.tbl_species_stretch.setMinimumHeight(360)
        lay.addWidget(self.tbl_species_stretch)
        return _scroll(w)

    def _tab_species(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        self.chart_species = ChartCanvas(height=3.6)
        lay.addWidget(self.chart_species)
        self.tbl_species = make_table()
        self.tbl_species.setMinimumHeight(300)
        lay.addWidget(self.tbl_species)
        row = QHBoxLayout()
        row.addWidget(QLabel("Größenklassen für:"))
        self.cb_size_species = QComboBox()
        self.cb_size_species.setMinimumWidth(180)
        self.cb_size_species.currentIndexChanged.connect(self._update_size_classes)
        row.addWidget(self.cb_size_species)
        row.addStretch()
        lay.addLayout(row)
        self.chart_size = ChartCanvas(height=3.0)
        lay.addWidget(self.chart_size)
        return _scroll(w)

    def _tab_matrix(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addWidget(_note("Wann wird welche Art gefangen? Dunklere Zellen = mehr Fänge."))
        self.tbl_species_month = make_table()
        lay.addWidget(self.tbl_species_month)
        return w

    def _tab_members(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addWidget(_note("Doppelklick auf eine Zeile filtert alle Auswertungen auf dieses Mitglied."))
        self.tbl_members = make_table()
        self.tbl_members.cellDoubleClicked.connect(self._member_clicked)
        lay.addWidget(self.tbl_members)
        return w

    def _tab_log(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Fangbuch durchsuchen (Name, Strecke, Art, Notiz …)")
        self.search.textChanged.connect(self._fill_log)
        lay.addWidget(self.search)
        self.tbl_log = make_table()
        lay.addWidget(self.tbl_log)
        return w

    def _tab_checks(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addWidget(_note("Auffälligkeiten sind Hinweise zur Prüfung, keine Feststellung von Verstößen. "
                            "Die Prüfgrenzen für Längen sind Erfahrungswerte."))
        self.tbl_checks = make_table()
        lay.addWidget(self.tbl_checks)
        return w

    def _tab_files(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        split = QSplitter(Qt.Vertical)
        self.lst_files = QListWidget()
        self.lst_files.setSelectionMode(QListWidget.ExtendedSelection)
        split.addWidget(self.lst_files)
        self.lst_import_log = QListWidget()
        split.addWidget(self.lst_import_log)
        lay.addWidget(QLabel("Geladene Fanglisten"))
        lay.addWidget(split)
        btn = QPushButton("Ausgewählte entfernen")
        btn.clicked.connect(self.remove_selected)
        lay.addWidget(btn, alignment=Qt.AlignLeft)
        return w

    # -- Import -------------------------------------------------------------
    def open_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(self, "Fanglisten öffnen", "", "PDF-Dateien (*.pdf)")
        self.import_paths([Path(f) for f in files])

    def open_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Ordner mit Fanglisten wählen")
        if folder:
            self.import_paths(sorted(p for p in Path(folder).rglob("*") if p.suffix.lower() == ".pdf"
                                     and p.is_file()))

    def dragEnterEvent(self, event) -> None:  # noqa: N802 - Qt-API
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:  # noqa: N802 - Qt-API
        paths: list[Path] = []
        for url in event.mimeData().urls():
            p = Path(url.toLocalFile())
            if p.is_dir():
                paths += sorted(x for x in p.rglob("*") if x.suffix.lower() == ".pdf" and x.is_file())
            elif p.suffix.lower() == ".pdf":
                paths.append(p)
        self.import_paths(paths)

    def import_paths(self, paths: list[Path]) -> None:
        if not paths or self._thread is not None:
            return
        self._import_counts = {"neu": 0, "ersetzt": 0, "ignoriert": 0, "fehler": 0}
        self._progress = QProgressDialog("Fanglisten werden eingelesen …", "Abbrechen", 0, len(paths), self)
        self._progress.setWindowModality(Qt.WindowModal)
        self._progress.setMinimumDuration(300)
        self._thread = QThread(self)
        self._worker = ImportWorker(paths)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.parsed.connect(self._on_parsed)
        self._worker.failed.connect(self._on_failed)
        self._worker.progress.connect(self._progress.setValue)
        self._progress.canceled.connect(self._worker.cancel)
        self._worker.finished.connect(self._on_import_done)
        self._thread.start()

    def _on_parsed(self, fl: FishingList) -> None:
        result = self.dataset.add(fl)
        self._import_counts[result] += 1
        self.lst_import_log.addItem(f"{fl.source.name}: {result} – {fl.label}, {len(fl.catches)} Fänge")

    def _on_failed(self, name: str, message: str) -> None:
        self._import_counts["fehler"] += 1
        self.errors.append(f"{name}: {message}")
        self.lst_import_log.addItem(f"{name}: FEHLER – {message}")

    def _on_import_done(self) -> None:
        self._thread.quit()
        self._thread.wait()
        self._thread = None
        self._progress.close()
        c = self._import_counts
        msg = f"Import: {c['neu']} neu, {c['ersetzt']} ersetzt, {c['ignoriert']} übersprungen, {c['fehler']} Fehler."
        self.statusBar().showMessage(msg)
        self.refresh(rebuild_filters=True)
        if c["fehler"]:
            QMessageBox.warning(self, "Import", msg + "\n\nDetails im Reiter „Dateien“.")

    # -- Aktionen -----------------------------------------------------------
    def clear_all(self) -> None:
        if self.dataset.lists and QMessageBox.question(self, "Alle entfernen",
                                                       "Alle geladenen Fanglisten entfernen?") != QMessageBox.Yes:
            return
        self.dataset.clear()
        self.errors.clear()
        self.lst_import_log.clear()
        self.refresh(rebuild_filters=True)

    def remove_selected(self) -> None:
        for item in self.lst_files.selectedItems():
            self.dataset.remove(item.data(Qt.UserRole))
        self.refresh(rebuild_filters=True)

    def export_excel(self) -> None:
        if not self.dataset.lists:
            QMessageBox.information(self, "Excel-Export", "Bitte zuerst Fanglisten laden.")
            return
        year = self.current_filter().year
        default = f"Fangauswertung_{year or 'alle'}.xlsx"
        path, _ = QFileDialog.getSaveFileName(self, "Excel-Export", default, "Excel-Arbeitsmappe (*.xlsx)")
        if not path:
            return
        try:
            saved = export_xlsx(self.view, path)
        except OSError as exc:
            QMessageBox.critical(self, "Excel-Export", f"Datei konnte nicht gespeichert werden:\n{exc.strerror}")
            return
        self.statusBar().showMessage(f"Gespeichert: {saved}")

    def _report_year(self) -> int | None:
        """Berichtsjahr: aus dem Jahresfilter, sonst das einzige bzw. per Auswahl."""
        years = self.dataset.years
        year = self.current_filter().year
        if year is not None or len(years) == 1:
            return year if year is not None else years[0]
        choice, ok = QInputDialog.getItem(self, "Behördenbericht", "Berichtsjahr:",
                                          [str(y) for y in reversed(years)], 0, False)
        return int(choice) if ok else None

    def export_authority_report(self) -> None:
        """Kumulierter Bericht ohne personenbezogene Daten (PDF + Excel)."""
        if not self.dataset.lists:
            QMessageBox.information(self, "Behördenbericht", "Bitte zuerst Fanglisten laden.")
            return
        year = self._report_year()
        if year is None:
            return
        warnings = [i for i in a.plausibility(a.apply_filter(self.dataset, a.Filter(year=year)))
                    if i.severity == "Warnung"]
        if warnings and QMessageBox.question(
                self, "Behördenbericht",
                f"Für {year} gibt es {len(warnings)} ungeklärte Auffälligkeiten (Reiter „Prüfung“).\n"
                "Sie würden unverändert in den Bericht einfließen. Trotzdem erstellen?") != QMessageBox.Yes:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Behördenbericht speichern",
                                              f"Jahresfangbericht_{year}.pdf", "PDF-Dokument (*.pdf)")
        if not path:
            return
        xlsx = Path(path).with_suffix(".xlsx")
        if xlsx.exists() and QMessageBox.question(
                self, "Behördenbericht", f"{xlsx.name} existiert bereits. Überschreiben?") != QMessageBox.Yes:
            return
        try:
            report = authority_report.build_report(self.dataset, year)
            pdf = authority_report.render_pdf(report, path)
            authority_report.render_xlsx(report, xlsx)
        except OSError as exc:
            QMessageBox.critical(self, "Behördenbericht", f"Datei konnte nicht gespeichert werden:\n{exc.strerror}")
            return
        self.statusBar().showMessage(f"Behördenbericht gespeichert: {pdf} und {xlsx.name}")
        QMessageBox.information(self, "Behördenbericht",
                                f"Gespeichert:\n{pdf}\n{xlsx}\n\nDer Bericht enthält nur Summen, "
                                "keine Namen oder Mitgliedsnummern. Bitte vor dem Versand prüfen.")

    def copy_findings(self) -> None:
        QGuiApplication.clipboard().setText("\n".join(f"• {f}" for f in a.findings(self.view)))
        self.statusBar().showMessage("Kernaussagen in die Zwischenablage kopiert.")

    def show_help(self) -> None:
        QMessageBox.information(self, "Hilfe", (
            "1. PDF-Fanglisten aus der Fangliste-App öffnen oder in das Fenster ziehen.\n"
            "2. Mit den Filtern oben auf Jahr, Strecke, Fischart oder Mitglied eingrenzen.\n"
            "3. Reiter „Wann“, „Wo“, „Was“ zeigen die Auswertungen, „Prüfung“ Auffälligkeiten.\n"
            "4. „Excel-Export“ speichert alle Auswertungen als Arbeitsmappe.\n"
            "5. „Behördenbericht“ erstellt den kumulierten Jahresbericht (PDF + Excel) ohne Mitgliederdaten.\n\n"
            "Gibt ein Mitglied mehrfach ab, zählt die zuletzt erstellte Liste.\n"
            "Alle Daten bleiben auf diesem Computer; es gibt keine Internetverbindung."))

    # -- Filter -------------------------------------------------------------
    def current_filter(self) -> a.Filter:
        year = self.cb_year.currentData()
        stretch = self.cb_stretch.currentData()
        species = self.cb_species.currentData()
        return a.Filter(
            year=year,
            stretches=frozenset({stretch}) if stretch else frozenset(),
            species=frozenset({species}) if species else frozenset(),
            member_key=self.cb_member.currentData(),
        )

    def reset_filters(self) -> None:
        self._updating_filters = True
        for cb in (self.cb_year, self.cb_stretch, self.cb_species, self.cb_member):
            cb.setCurrentIndex(0)
        self._updating_filters = False
        self.refresh()

    def _filter_changed(self) -> None:
        if not self._updating_filters:
            self.refresh()

    def _rebuild_filters(self) -> None:
        self._updating_filters = True
        prev = {cb: cb.currentData() for cb in (self.cb_year, self.cb_stretch, self.cb_species, self.cb_member)}
        lists = list(self.dataset.lists.values())
        catches = [c for fl in lists for c in fl.catches]
        options = {
            self.cb_year: [(str(y), y) for y in self.dataset.years],
            self.cb_stretch: [(s, s) for s in a.order_names(
                set(config.STRETCH_SHORT_NAMES) | {c.stretch for c in catches}, config.STRETCH_SHORT_NAMES)],
            self.cb_species: [(s, s) for s in a.order_names({c.species for c in catches}, config.ALL_SPECIES)],
            self.cb_member: [(f"{fl.label} – {fl.year}", fl.key)
                             for fl in sorted(lists, key=lambda f: (f.label.casefold(), f.year))],
        }
        for cb, opts in options.items():
            cb.clear()
            cb.addItem(ALL, None)
            for text, data in opts:
                cb.addItem(text, data)
            idx = cb.findData(prev[cb]) if prev[cb] is not None else 0
            cb.setCurrentIndex(max(idx, 0))
        # Standard: jüngstes Jahr, wenn mehrere Jahre geladen sind
        if prev[self.cb_year] is None and len(self.dataset.years) > 1:
            self.cb_year.setCurrentIndex(self.cb_year.count() - 1)
        self._updating_filters = False

    def _member_clicked(self, row: int, _col: int) -> None:
        key = self.tbl_members.item(row, 0).data(Qt.UserRole + 1)
        idx = self.cb_member.findData(key)
        if idx >= 0:
            self.cb_member.setCurrentIndex(idx)
            self.tabs.setCurrentIndex(0)

    # -- Aktualisierung -----------------------------------------------------
    def refresh(self, rebuild_filters: bool = False) -> None:
        if rebuild_filters:
            self._rebuild_filters()
        self.view = a.apply_filter(self.dataset, self.current_filter())
        self._fill_overview()
        self._fill_time()
        self._fill_stretch()
        self._fill_species()
        self._fill_matrix()
        self._fill_members()
        self._fill_log()
        self._fill_checks()
        self._fill_files()

    def _fill_overview(self) -> None:
        k = a.kpis(self.view)
        restricted = self.view.flt.restricts_catches
        values = {
            "lists": str(k.lists), "catches": str(k.catches), "taken": str(k.taken),
            "released": str(k.released), "take_rate": _pct(k.take_rate),
            "days": str(k.days_success + k.days_fail), "success": _pct(k.success_rate),
            "cpd": "–" if restricted else a.fmt_num(k.catches_per_day),
            "nocatch": str(k.lists_without_catch), "species": str(k.species_count),
        }
        for key, v in values.items():
            self.tiles[key].set(v)
        # Texte stammen teils aus PDFs (z. B. Notizen) → vor der HTML-Anzeige maskieren
        self.findings.setText("".join(f"<p>• {html.escape(f)}</p>" for f in a.findings(self.view)))
        months = a.by_month(self.view)
        self.chart_overview.stacked_bars(
            "Fänge je Monat", config.MONTHS_SHORT,
            [("entnommen", [m.taken for m in months], COLOR_TAKEN),
             ("zurück", [m.released for m in months], COLOR_RELEASED)])

    def _fill_time(self) -> None:
        months = a.by_month(self.view)
        restricted = self.view.flt.restricts_catches
        self.time_note.setText(
            "Hinweis: Angeltage werden im PDF nur je Monat und nicht je Strecke/Art angegeben. "
            "Bei aktivem Strecken- oder Artfilter beziehen sich Angeltage daher auf alle Strecken/Arten; "
            "„Fänge je Angeltag“ wird dann nicht berechnet." if restricted else
            "„Fänge je Angeltag“ zeigt, in welchen Monaten trotz Angelns wenig gefangen wurde.")
        self.chart_month.stacked_bars(
            "Fänge je Monat", config.MONTHS_SHORT,
            [("entnommen", [m.taken for m in months], COLOR_TAKEN),
             ("zurück", [m.released for m in months], COLOR_RELEASED)])
        self.chart_cpd.bars("Fänge je Angeltag", config.MONTHS_SHORT,
                            [None if restricted else m.catches_per_day for m in months], fmt="{:.1f}")
        self.chart_days.stacked_bars(
            "Angeltage je Monat", config.MONTHS_SHORT,
            [("erfolgreich", [m.days_success for m in months], COLOR_TAKEN),
             ("ohne Erfolg", [m.days_fail for m in months], COLOR_RELEASED)])
        weekdays = a.by_weekday(self.view)
        self.chart_weekday.bars("Fänge je Wochentag", [w[0][:2] for w in weekdays], [w[1] for w in weekdays])
        fill_table(self.tbl_month, ["Monat", "entnommen", "zurück", "Fänge", "Angeltage erfolgreich",
                                    "Angeltage ohne Erfolg", "aktive Mitglieder", "Fänge je Angeltag"],
                   [[config.MONTHS[m.month - 1], m.taken, m.released, m.catches, m.days_success, m.days_fail,
                     m.anglers, None if restricted else m.catches_per_day] for m in months])
        fill_table(self.tbl_weekday, ["Wochentag", "Fänge", "Fangtage"], [list(w) for w in weekdays])

    def _fill_stretch(self) -> None:
        rows = a.by_stretch(self.view)
        self.chart_stretch.stacked_bars(
            "Fänge je Strecke", [r.stretch for r in rows],
            [("entnommen", [r.taken for r in rows], COLOR_TAKEN),
             ("zurück", [r.released for r in rows], COLOR_RELEASED)], horizontal=True)
        fill_table(self.tbl_stretch, ["Strecke", "entnommen", "zurück", "Fänge", "Mitglieder mit Fang",
                                      "Arten", "häufigste Art"],
                   [[r.stretch, r.taken, r.released, r.catches, r.anglers, r.species, r.top_species] for r in rows])
        names, stretches, matrix = a.species_by_stretch(self.view)
        fill_table(self.tbl_species_stretch, ["Fischart", *stretches, "Summe"],
                   [[n, *row, sum(row)] for n, row in zip(names, matrix, strict=True)], heat=True)

    def _fill_species(self) -> None:
        rows = a.by_species(self.view)
        self.chart_species.stacked_bars(
            "Fänge je Fischart", [r.species for r in rows],
            [("entnommen", [r.taken for r in rows], COLOR_TAKEN),
             ("zurück", [r.released for r in rows], COLOR_RELEASED)], horizontal=True)
        fill_table(self.tbl_species, ["Fischart", "entnommen", "zurück", "Fänge", "Entnahmequote", "min cm",
                                      "Ø cm", "Median cm", "max cm", "Mitglieder"],
                   [[r.species, r.taken, r.released, r.catches, r.take_rate, r.min_cm, r.avg_cm, r.median_cm,
                     r.max_cm, r.anglers] for r in rows], percent_cols=(4,))
        current = self.cb_size_species.currentText()
        self.cb_size_species.blockSignals(True)
        self.cb_size_species.clear()
        self.cb_size_species.addItems([r.species for r in rows])
        idx = self.cb_size_species.findText(current)
        self.cb_size_species.setCurrentIndex(max(idx, 0))
        self.cb_size_species.blockSignals(False)
        self._update_size_classes()

    def _update_size_classes(self) -> None:
        species = self.cb_size_species.currentText()
        if not species:
            self.chart_size.stacked_bars("Größenklassen", [], [])
            return
        labels, taken, released = a.size_classes(self.view, species)
        self.chart_size.stacked_bars(f"Größenklassen {species} (cm)", labels,
                                     [("entnommen", taken, COLOR_TAKEN), ("zurück", released, COLOR_RELEASED)])

    def _fill_matrix(self) -> None:
        names, matrix = a.species_by_month(self.view)
        fill_table(self.tbl_species_month, ["Fischart", *config.MONTHS_SHORT, "Summe"],
                   [[n, *row, sum(row)] for n, row in zip(names, matrix, strict=True)], heat=True)

    def _fill_members(self) -> None:
        rows = a.by_member(self.view)
        fill_table(self.tbl_members, ["Name", "Mitgliedsnr.", "Jahr", "entnommen", "zurück", "Fänge",
                                      "Angeltage erfolgreich", "Angeltage ohne Erfolg", "Erfolgsquote",
                                      "häufigste Art", "Hinweise", "Datei"],
                   [[m.name, m.member_no, m.year, m.taken, m.released, m.catches, m.days_success, m.days_fail,
                     m.success_rate, m.top_species, m.warnings, m.source] for m in rows],
                   percent_cols=(8,), keys=[m.key for m in rows])

    def _fill_log(self) -> None:
        labels = {fl.key: fl for fl in self.view.lists}
        needle = self.search.text().strip().casefold()
        rows = []
        for c in self.view.catches:
            fl = labels[c.member_key]
            row = [c.date, fl.name, fl.member_no, c.stretch, c.species, c.length_cm, c.disposition, c.note]
            if needle and needle not in " ".join(str(v) for v in row).casefold() + c.date.strftime(" %d.%m.%Y"):
                continue
            rows.append(row)
        fill_table(self.tbl_log, ["Datum", "Name", "Mitgliedsnr.", "Strecke", "Fischart", "Länge cm",
                                  "Verbleib", "Notiz"], rows)

    def _fill_checks(self) -> None:
        issues = a.plausibility(self.view)
        rows = [[i.severity, i.member, i.message] for i in issues]
        rows += [["Import", "–", m] for m in self.dataset.log + self.errors]
        fill_table(self.tbl_checks, ["Art", "Mitglied", "Meldung"], rows)
        self.tabs.setTabText(7, f"Prüfung ({len(rows)})" if rows else "Prüfung")

    def _fill_files(self) -> None:
        self.lst_files.clear()
        for fl in sorted(self.dataset.lists.values(), key=lambda f: (f.year, f.label.casefold())):
            created = fl.created_at.strftime("%d.%m.%Y %H:%M") if fl.created_at else "unbekannt"
            self.lst_files.addItem(f"{fl.year} · {fl.label} · {len(fl.catches)} Fänge · erstellt {created} · "
                                   f"{fl.source}")
            self.lst_files.item(self.lst_files.count() - 1).setData(Qt.UserRole, fl.key)

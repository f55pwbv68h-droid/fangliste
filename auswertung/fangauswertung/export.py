"""Export der Auswertung als Excel-Arbeitsmappe."""

from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from . import analysis as a
from . import config

_HEAD_FILL = PatternFill("solid", fgColor="1F5C63")
_HEAD_FONT = Font(bold=True, color="FFFFFF")
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def safe_cell(value):
    """Schützt vor Formel-Injection: Texte, die wie Formeln beginnen, werden entschärft."""
    if isinstance(value, str):
        cleaned = "".join(ch for ch in value if ch >= " " or ch == "\t")
        if cleaned.startswith(_FORMULA_PREFIXES):
            return "'" + cleaned
        return cleaned
    return value


def add_sheet(wb: Workbook, title: str, header: list[str], rows: list[list]) -> None:
    ws = wb.create_sheet(title)
    ws.append([safe_cell(h) for h in header])
    for cell in ws[1]:
        cell.fill = _HEAD_FILL
        cell.font = _HEAD_FONT
        cell.alignment = Alignment(vertical="center")
    for row in rows:
        ws.append([safe_cell(v) for v in row])
    ws.freeze_panes = "A2"
    for idx, _ in enumerate(header, start=1):
        width = max((len(str(ws.cell(r, idx).value or "")) for r in range(1, ws.max_row + 1)), default=8)
        ws.column_dimensions[get_column_letter(idx)].width = min(max(width + 2, 8), 60)
    if rows:
        ws.auto_filter.ref = ws.dimensions


_PERCENT_HEADERS = {"Entnahmequote", "Erfolgsquote"}


def _apply_number_formats(wb: Workbook) -> None:
    for ws in wb.worksheets:
        headers = [c.value for c in ws[1]]
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                header = headers[cell.column - 1]
                if ws.title == "Kennzahlen" and header == "Wert":
                    header = str(ws.cell(cell.row, 1).value)
                if cell.is_date:
                    cell.number_format = "DD.MM.YYYY"
                elif isinstance(cell.value, float):
                    percent = header in _PERCENT_HEADERS or "quote" in header.casefold()
                    cell.number_format = "0%" if percent else "0.00"


def _pct(v: float | None):
    return None if v is None else round(v, 4)


def build_workbook(view: a.View) -> Workbook:
    wb = Workbook()
    wb.remove(wb.active)
    k = a.kpis(view)

    add_sheet(wb, "Kernaussagen", ["Kernaussage"], [[f] for f in a.findings(view)])
    add_sheet(wb, "Kennzahlen", ["Kennzahl", "Wert"], [
        ["Fanglisten", k.lists], ["davon ohne Fang", k.lists_without_catch],
        ["Fänge gesamt", k.catches], ["entnommen", k.taken], ["zurückgesetzt", k.released],
        ["Entnahmequote", _pct(k.take_rate)], ["Angeltage erfolgreich", k.days_success],
        ["Angeltage ohne Erfolg", k.days_fail], ["Erfolgsquote Angeltage", _pct(k.success_rate)],
        ["Fänge je Angeltag", k.catches_per_day], ["Fänge je Fangliste", k.catches_per_member],
        ["Anzahl Fischarten", k.species_count],
    ])
    add_sheet(wb, "Monate", ["Monat", "entnommen", "zurück", "Fänge", "Angeltage erfolgreich",
                          "Angeltage ohne Erfolg", "aktive Mitglieder", "Fänge je Angeltag"],
           [[config.MONTHS[m.month - 1], m.taken, m.released, m.catches, m.days_success, m.days_fail,
             m.anglers, m.catches_per_day] for m in a.by_month(view)])
    add_sheet(wb, "Wochentage", ["Wochentag", "Fänge", "Fangtage"], [list(r) for r in a.by_weekday(view)])
    add_sheet(wb, "Strecken", ["Strecke", "entnommen", "zurück", "Fänge", "Mitglieder", "Arten", "häufigste Art"],
           [[s.stretch, s.taken, s.released, s.catches, s.anglers, s.species, s.top_species]
            for s in a.by_stretch(view)])
    add_sheet(wb, "Fischarten", ["Fischart", "entnommen", "zurück", "Fänge", "Entnahmequote", "min cm",
                              "Ø cm", "Median cm", "max cm", "Mitglieder"],
           [[r.species, r.taken, r.released, r.catches, _pct(r.take_rate), r.min_cm, r.avg_cm,
             r.median_cm, r.max_cm, r.anglers] for r in a.by_species(view)])
    names, stretches, matrix = a.species_by_stretch(view)
    add_sheet(wb, "Art x Strecke", ["Fischart", *stretches, "Summe"],
           [[n, *row, sum(row)] for n, row in zip(names, matrix, strict=True)])
    names, matrix = a.species_by_month(view)
    add_sheet(wb, "Art x Monat", ["Fischart", *config.MONTHS_SHORT, "Summe"],
           [[n, *row, sum(row)] for n, row in zip(names, matrix, strict=True)])
    size_rows = []
    for r in a.by_species(view):
        labels, taken, released = a.size_classes(view, r.species)
        for lbl, t, rel in zip(labels, taken, released, strict=True):
            if t or rel:
                size_rows.append([r.species, lbl, t, rel, t + rel])
    add_sheet(wb, "Größenklassen", ["Fischart", "Klasse (cm)", "entnommen", "zurück", "gesamt"], size_rows)
    add_sheet(wb, "Mitglieder", ["Name", "Mitgliedsnr.", "Jahr", "entnommen", "zurück", "Fänge",
                              "Angeltage erfolgreich", "Angeltage ohne Erfolg", "Erfolgsquote",
                              "häufigste Art", "Datei", "Hinweise"],
           [[m.name, m.member_no, m.year, m.taken, m.released, m.catches, m.days_success, m.days_fail,
             _pct(m.success_rate), m.top_species, m.source, m.warnings] for m in a.by_member(view)])
    labels = {fl.key: fl for fl in view.lists}
    add_sheet(wb, "Fangbuch", ["Datum", "Name", "Mitgliedsnr.", "Strecke", "Fischart", "Länge cm",
                            "Verbleib", "Notiz"],
           [[c.date, labels[c.member_key].name, labels[c.member_key].member_no, c.stretch, c.species,
             c.length_cm, c.disposition, c.note] for c in view.catches])
    add_sheet(wb, "Prüfung", ["Art", "Mitglied", "Meldung"],
           [[i.severity, i.member, i.message] for i in a.plausibility(view)])

    _apply_number_formats(wb)
    return wb


def export_xlsx(view: a.View, path: str | Path) -> Path:
    path = Path(path)
    if path.suffix.lower() != ".xlsx":
        path = path.with_suffix(".xlsx")
    build_workbook(view).save(path)
    return path

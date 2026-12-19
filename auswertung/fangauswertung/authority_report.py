"""Kumulierter Jahresbericht für die Fischereibehörde.

Enthält ausschließlich Summen über alle Fanglisten eines Jahres – keine Namen,
Mitgliedsnummern oder Einzelfänge (Datenminimierung, DSGVO Art. 5 Abs. 1 lit. c).
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from . import analysis as a
from . import config
from .export import add_sheet, safe_cell

TITLE = "Jahresfangbericht für die Fischereibehörde"


# ---------------------------------------------------------------------------
# Datenmodell
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SpeciesMonthly:
    """Entnahmen/Rückgaben einer Art je Größenklasse (Zeilen) und Monat (12 Spalten)."""

    species: str
    class_labels: list[str]
    taken: list[list[int]]      # [Klasse][Monat]
    released: list[list[int]]   # [Klasse][Monat]

    @property
    def taken_by_month(self) -> list[int]:
        return [sum(row[m] for row in self.taken) for m in range(12)]

    @property
    def released_by_month(self) -> list[int]:
        return [sum(row[m] for row in self.released) for m in range(12)]

    @property
    def total_taken(self) -> int:
        return sum(self.taken_by_month)

    @property
    def total_released(self) -> int:
        return sum(self.released_by_month)


@dataclass
class AuthorityReport:
    year: int
    club: str
    lists_count: int
    created_at: datetime
    days_success: list[int]
    days_fail: list[int]
    species: list[SpeciesMonthly]
    stretches: list[tuple[str, int, int]]          # (Strecke, entnommen, zurück)
    other_species: list[tuple[str, int, int]]      # "Sonstige" laut Notiz: (Angabe, entnommen, zurück)
    notes: list[str] = field(default_factory=list)

    @property
    def taken_by_month(self) -> list[int]:
        return [sum(s.taken_by_month[m] for s in self.species) for m in range(12)]

    @property
    def released_by_month(self) -> list[int]:
        return [sum(s.released_by_month[m] for s in self.species) for m in range(12)]

    @property
    def total_taken(self) -> int:
        return sum(s.total_taken for s in self.species)

    @property
    def total_released(self) -> int:
        return sum(s.total_released for s in self.species)


def build_report(ds: a.Dataset, year: int, created_at: datetime | None = None) -> AuthorityReport:
    """Fasst alle Fanglisten eines Jahres zusammen. Wirft ValueError ohne Daten."""
    view = a.apply_filter(ds, a.Filter(year=year))  # bewusst ohne Strecken-/Art-/Mitgliedsfilter
    if not view.lists:
        raise ValueError(f"Für {year} sind keine Fanglisten geladen.")

    species_blocks = []
    for name in a.order_names({c.species for c in view.catches}, config.ALL_SPECIES):
        bounds = config.class_bounds(name)
        labels = config.class_labels(bounds)
        taken = [[0] * 12 for _ in labels]
        released = [[0] * 12 for _ in labels]
        for c in view.catches:
            if c.species == name:
                target = taken if c.kept else released
                target[config.class_index(bounds, c.length_cm)][c.date.month - 1] += 1
        species_blocks.append(SpeciesMonthly(name, labels, taken, released))

    others: Counter[tuple[str, bool]] = Counter()
    for c in view.catches:
        if c.species == "Sonstige":
            label = (c.note or "ohne Angabe").strip()[:40]
            others[(label, c.kept)] += 1
    other_rows = sorted({lbl for lbl, _ in others}, key=str.casefold)

    club = Counter(fl.club for fl in view.lists).most_common(1)[0][0]
    stretch_rows = [(r.stretch, r.taken, r.released) for r in a.by_stretch(view)]
    report = AuthorityReport(
        year=year,
        club=club,
        lists_count=len(view.lists),
        created_at=created_at or datetime.now(),
        days_success=[sum(fl.days_success[m] for fl in view.lists) for m in range(12)],
        days_fail=[sum(fl.days_fail[m] for fl in view.lists) for m in range(12)],
        species=species_blocks,
        stretches=stretch_rows,
        other_species=[(lbl, others[(lbl, True)], others[(lbl, False)]) for lbl in other_rows],
    )
    report.notes = [
        f"Datengrundlage: {report.lists_count} abgegebene Fanglisten des Jahres {year} "
        f"(je Mitglied die zuletzt erstellte Fassung).",
        "Angeltag erfolgreich = Tag mit mindestens einem Fang; ohne Erfolg = als Angeltag ohne Fang gemeldet. "
        "Angeltage werden je Mitglied gezählt.",
        "Größenklassen in cm wie auf der Fangliste des Vereins; Länge in ganzen Zentimetern.",
        "Rückgabe = gefangen und zurückgesetzt.",
    ]
    return report


# ---------------------------------------------------------------------------
# Tabelleninhalte (gemeinsam für PDF und Excel)
# ---------------------------------------------------------------------------

def _row(label: str, values: list[int], *, prefix: list[str] | None = None) -> list:
    return [*(prefix or []), label, *values, sum(values)]


def days_table(r: AuthorityReport) -> tuple[list[str], list[list]]:
    head = ["", *config.MONTHS_SHORT, "Gesamt"]
    total = [s + f for s, f in zip(r.days_success, r.days_fail, strict=True)]
    return head, [_row("erfolgreich", r.days_success), _row("ohne Erfolg", r.days_fail),
                  _row("gesamt", total)]


def totals_month_table(r: AuthorityReport) -> tuple[list[str], list[list]]:
    head = ["", *config.MONTHS_SHORT, "Gesamt"]
    total = [t + rl for t, rl in zip(r.taken_by_month, r.released_by_month, strict=True)]
    return head, [_row("Entnahmen", r.taken_by_month), _row("Rückgaben", r.released_by_month),
                  _row("gefangen gesamt", total)]


def totals_species_table(r: AuthorityReport) -> tuple[list[str], list[list]]:
    rows = [[s.species, s.total_taken, s.total_released, s.total_taken + s.total_released] for s in r.species]
    rows.append(["Summe", r.total_taken, r.total_released, r.total_taken + r.total_released])
    return ["Fischart", "Entnahmen", "Rückgaben", "gesamt"], rows


def species_table(s: SpeciesMonthly) -> tuple[list[str], list[list]]:
    head = ["Größe (cm)", "", *config.MONTHS_SHORT, "Summe"]
    rows = []
    for i, label in enumerate(s.class_labels):
        rows.append(_row("Entnahme", s.taken[i], prefix=[label]))
        rows.append(_row("Rückgabe", s.released[i], prefix=[""]))
    rows.append(_row("Entnahmen", s.taken_by_month, prefix=["Summe"]))
    rows.append(_row("Rückgaben", s.released_by_month, prefix=[""]))
    return head, rows


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------

def render_pdf(r: AuthorityReport, path: str | Path, remark: str | None = None) -> Path:
    """remark: optionaler, rot hervorgehobener Hinweis unter dem Titel (z. B. „Beispiel“)."""
    from xml.sax.saxutils import escape

    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        CondPageBreak,
        KeepTogether,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    path = Path(path)
    if path.suffix.lower() != ".pdf":
        path = path.with_suffix(".pdf")
    primary = colors.HexColor("#1F5C63")
    light = colors.HexColor("#D7E9EB")
    calc = colors.HexColor("#EDEDED")
    grid = colors.HexColor("#A6A6A6")

    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=styles["Title"], fontSize=16, textColor=primary, alignment=0, spaceAfter=2)
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=11.5, textColor=primary, spaceBefore=8,
                        spaceAfter=4)
    h3 = ParagraphStyle("h3", parent=styles["Heading3"], fontSize=10, spaceBefore=6, spaceAfter=2)
    body = ParagraphStyle("body", parent=styles["BodyText"], fontSize=8.5, leading=11)

    def fmt(v):
        # Tabellenzellen (str) zeichnet reportlab wörtlich – keine Maskierung nötig, anders als in Paragraphs
        if isinstance(v, int):
            return str(v) if v else "–"
        return str(v)

    def table(head: list[str], rows: list[list], widths: list[float], *, total_rows: int = 0,
              first_cols: int = 1, zebra_pairs: bool = False, size: float = 8, pad: float = 2) -> Table:
        data = [list(head)] + [[fmt(v) for v in row] for row in rows]
        t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
        style = [
            ("FONT", (0, 0), (-1, -1), "Helvetica", size),
            ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", size),
            ("BACKGROUND", (0, 0), (-1, 0), light),
            ("TEXTCOLOR", (0, 0), (-1, 0), primary),
            ("GRID", (0, 0), (-1, -1), 0.4, grid),
            ("ALIGN", (first_cols, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), pad),
            ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
            ("BACKGROUND", (-1, 1), (-1, -1), calc),
            ("FONT", (-1, 1), (-1, -1), "Helvetica-Bold", size),
        ]
        if total_rows:
            style += [("BACKGROUND", (0, -total_rows), (-1, -1), calc),
                      ("FONT", (0, -total_rows), (-1, -1), "Helvetica-Bold", size)]
        if zebra_pairs:
            body_rows = len(rows) - total_rows
            for i in range(0, body_rows, 4):
                style.append(("BACKGROUND", (0, 1 + i), (-2, 2 + i), colors.HexColor("#F7FAFA")))
        t.setStyle(TableStyle(style))
        return t

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.HexColor("#595959"))
        canvas.drawString(doc.leftMargin, 10 * mm, f"{TITLE} {r.year} – {r.club}")
        canvas.drawRightString(doc.pagesize[0] - doc.rightMargin, 10 * mm, f"Seite {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(str(path), pagesize=landscape(A4), leftMargin=14 * mm, rightMargin=14 * mm,
                            topMargin=12 * mm, bottomMargin=16 * mm, title=f"{TITLE} {r.year}",
                            author=r.club, subject="Kumulierte Fangstatistik", creator="Fangauswertung")
    width = doc.width
    month_w = (width - 95 - 55) / 12
    story = [
        Paragraph(f"{TITLE} {r.year}", h1),
        *([Paragraph(f'<font color="#9C0006"><b>{escape(remark)}</b></font>', body)] if remark else []),
        Paragraph(f"<b>Verein:</b> {escape(r.club)} &nbsp;&nbsp; <b>Berichtsjahr:</b> {r.year} &nbsp;&nbsp; "
                  f"<b>Ausgewertete Fanglisten:</b> {r.lists_count} &nbsp;&nbsp; "
                  f"<b>Erstellt:</b> {r.created_at:%d.%m.%Y}", body),
        Paragraph("<b>Gewässerstrecken:</b> " + escape("; ".join(t for _, t in config.STRETCHES)), body),
        Spacer(1, 4),
    ]

    story.append(Paragraph("1. Angeltage je Monat", h2))
    head, rows = days_table(r)
    story.append(table(head, rows, [95] + [month_w] * 12 + [55], total_rows=1))

    story.append(Paragraph("2. Gesamtentnahmen und Rückgaben", h2))
    head, rows = totals_month_table(r)
    story.append(Paragraph("2a. je Monat (alle Fischarten)", h3))
    story.append(table(head, rows, [95] + [month_w] * 12 + [55], total_rows=1))
    head, rows = totals_species_table(r)
    sp_block = [Paragraph("2b. je Fischart (Jahressumme)", h3),
                table(head, rows, [160, 80, 80, 80], total_rows=1)]
    story.append(KeepTogether(sp_block))
    if r.stretches:
        rows = [[s, t, rl, t + rl] for s, t, rl in r.stretches]
        rows.append(["Summe", r.total_taken, r.total_released, r.total_taken + r.total_released])
        story.append(KeepTogether([Paragraph("2c. je Gewässerstrecke (Jahressumme)", h3),
                                   table(["Strecke", "Entnahmen", "Rückgaben", "gesamt"], rows,
                                         [160, 80, 80, 80], total_rows=1)]))
    if r.other_species:
        rows = [[lbl, t, rl, t + rl] for lbl, t, rl in r.other_species]
        story.append(KeepTogether([
            Paragraph("2d. Davon „Sonstige“ – Fischart laut Angabe der Mitglieder", h3),
            table(["Angabe", "Entnahmen", "Rückgaben", "gesamt"], rows, [160, 80, 80, 80])]))

    story.append(CondPageBreak(90 * mm))
    story.append(Paragraph("3. Entnahmen und Rückgaben je Fischart, Größe und Monat", h2))
    if not r.species:
        story.append(Paragraph("Im Berichtsjahr wurden keine Fänge gemeldet.", body))
    size_w = (width - 62 - 58 - 50) / 12
    for s in r.species:
        head, rows = species_table(s)
        block = [Paragraph(f"{escape(s.species)} – Entnahmen {s.total_taken}, Rückgaben {s.total_released}", h3),
                 table(head, rows, [62, 58] + [size_w] * 12 + [50], total_rows=2, first_cols=2,
                       zebra_pairs=True, size=7.5, pad=0.8)]
        story.append(KeepTogether(block))

    story.append(Paragraph("4. Hinweise zur Erhebung", h2))
    for n in r.notes:
        story.append(Paragraph(f"• {escape(n)}", body))
    story.append(Spacer(1, 14))
    sig = Table([["Ort, Datum", "", "Unterschrift (Vorstand)"], ["", "", ""]],
                colWidths=[180, 60, 220], rowHeights=[12, 26], hAlign="LEFT")
    sig.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "Helvetica", 8),
                             ("LINEBELOW", (0, 1), (0, 1), 0.6, colors.black),
                             ("LINEBELOW", (2, 1), (2, 1), 0.6, colors.black),
                             ("VALIGN", (0, 0), (-1, -1), "BOTTOM")]))
    story.append(KeepTogether([sig]))
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return path


# ---------------------------------------------------------------------------
# Excel
# ---------------------------------------------------------------------------

def render_xlsx(r: AuthorityReport, path: str | Path) -> Path:
    from openpyxl import Workbook

    path = Path(path)
    if path.suffix.lower() != ".xlsx":
        path = path.with_suffix(".xlsx")
    wb = Workbook()
    wb.remove(wb.active)
    add_sheet(wb, "Bericht", ["Angabe", "Wert"], [
        ["Bericht", f"{TITLE} {r.year}"], ["Verein", r.club], ["Berichtsjahr", r.year],
        ["Ausgewertete Fanglisten", r.lists_count], ["Erstellt", r.created_at.strftime("%d.%m.%Y")],
        ["Entnahmen gesamt", r.total_taken], ["Rückgaben gesamt", r.total_released],
        ["Angeltage erfolgreich", sum(r.days_success)], ["Angeltage ohne Erfolg", sum(r.days_fail)],
        *[["Hinweis", n] for n in r.notes],
    ])
    for title, (head, rows) in (("Angeltage", days_table(r)), ("Gesamt je Monat", totals_month_table(r)),
                                ("Gesamt je Fischart", totals_species_table(r))):
        add_sheet(wb, title, head, rows)
    add_sheet(wb, "Gesamt je Strecke", ["Strecke", "Entnahmen", "Rückgaben", "gesamt"],
              [[s, t, rl, t + rl] for s, t, rl in r.stretches])
    if r.other_species:
        add_sheet(wb, "Sonstige laut Angabe", ["Angabe", "Entnahmen", "Rückgaben", "gesamt"],
                  [[lbl, t, rl, t + rl] for lbl, t, rl in r.other_species])
    # Eine lange Tabelle (filterbar) statt eines Blatts je Art
    detail = []
    for s in r.species:
        for i, label in enumerate(s.class_labels):
            for kind, values in (("Entnahme", s.taken[i]), ("Rückgabe", s.released[i])):
                detail.append([s.species, label, kind, *values, sum(values)])
    add_sheet(wb, "Art-Größe-Monat", ["Fischart", "Größe (cm)", "Verbleib", *config.MONTHS_SHORT, "Summe"],
              [[safe_cell(v) for v in row] for row in detail])
    wb.save(path)
    return path

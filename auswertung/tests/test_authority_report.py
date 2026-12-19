"""Tests für den kumulierten Behördenbericht."""

from datetime import datetime

import openpyxl
import pdfplumber
import pytest

from fangauswertung import analysis as a
from fangauswertung import authority_report as ar
from fangauswertung.parser import parse_pdf

from .conftest import make_list

CREATED = datetime(2028, 1, 15, 10, 0)


def _ds():
    ds = a.Dataset()
    ds.add(make_list("1", [
        ("2027-04-03", "Westicker Wehr", "Aal", 62, True),
        ("2027-04-03", "Westicker Wehr", "Aal", 30, False),
        ("2027-05-14", "Langschede", "Barsch", 27, False),
        ("2027-05-20", "Langschede", "Sonstige", 20, False, "Sonnenbarsch"),
    ], name="Geheim Mitglied", fail=[0, 0, 2] + [0] * 9))
    ds.add(make_list("2", [("2027-04-10", "Langschede", "Aal", 65, True)], name="Zweites Mitglied"))
    ds.add(make_list("3", [("2028-04-10", "Langschede", "Aal", 65, True)], year=2028))
    return ds


def test_report_sums_by_month_species_and_size():
    r = ar.build_report(_ds(), 2027, CREATED)
    assert r.lists_count == 2 and r.year == 2027
    assert r.days_success[3] == 2 and r.days_success[4] == 2 and r.days_fail[2] == 2
    assert (r.total_taken, r.total_released) == (2, 3)
    aal = next(s for s in r.species if s.species == "Aal")
    i60 = aal.class_labels.index("60–69")
    assert aal.taken[i60][3] == 2                 # zwei 60–69-cm-Aale im April entnommen
    assert aal.released[0][3] == 1                # einer unter 35 cm zurück
    assert aal.taken_by_month[3] == 2 and aal.total_released == 1
    assert r.taken_by_month[3] == 2 and r.released_by_month[4] == 2
    assert r.other_species == [("Sonnenbarsch", 0, 1)]
    assert [s.species for s in r.species] == ["Aal", "Barsch", "Sonstige"]


def test_report_ignores_gui_filters_and_other_years():
    r = ar.build_report(_ds(), 2028, CREATED)
    assert r.lists_count == 1 and r.total_taken == 1


def test_report_without_lists_raises():
    with pytest.raises(ValueError):
        ar.build_report(_ds(), 2030)


def test_tables_have_totals():
    r = ar.build_report(_ds(), 2027, CREATED)
    head, rows = ar.days_table(r)
    assert head[-1] == "Gesamt" and rows[2][-1] == sum(r.days_success) + sum(r.days_fail)
    _, rows = ar.totals_species_table(r)
    assert rows[-1] == ["Summe", 2, 3, 5]
    _, rows = ar.species_table(r.species[0])
    assert rows[-2][1] == "Entnahmen" and rows[-2][-1] == 2


def test_pdf_contains_aggregates_but_no_personal_data(tmp_path):
    r = ar.build_report(_ds(), 2027, CREATED)
    pdf = ar.render_pdf(r, tmp_path / "bericht")
    assert pdf.suffix == ".pdf"
    with pdfplumber.open(pdf) as doc:
        text = "\n".join(p.extract_text() or "" for p in doc.pages)
    assert "Jahresfangbericht für die Fischereibehörde 2027" in text
    assert "Angeltage je Monat" in text and "Entnahmen und Rückgaben je Fischart, Größe und Monat" in text
    assert "Sonnenbarsch" in text
    assert "Geheim" not in text and "Zweites Mitglied" not in text
    assert "Mitgliedsnr" not in text


def test_pdf_escapes_markup_from_notes(tmp_path):
    ds = a.Dataset()
    ds.add(make_list("1", [("2027-03-01", "Langschede", "Sonstige", 20, False, "<b>X</b> & Co")]))
    pdf = ar.render_pdf(ar.build_report(ds, 2027, CREATED), tmp_path / "x.pdf")
    with pdfplumber.open(pdf) as doc:
        text = "\n".join(p.extract_text() or "" for p in doc.pages)
    assert "<b>X</b> & Co" in text


def test_xlsx_contains_detail_and_no_personal_data(tmp_path):
    r = ar.build_report(_ds(), 2027, CREATED)
    out = ar.render_xlsx(r, tmp_path / "bericht.xlsx")
    wb = openpyxl.load_workbook(out)
    assert {"Bericht", "Angeltage", "Gesamt je Monat", "Gesamt je Fischart", "Art-Größe-Monat"} <= set(wb.sheetnames)
    values = [c.value for ws in wb for row in ws.iter_rows() for c in row]
    assert not any(isinstance(v, str) and ("Geheim" in v or "Zweites" in v) for v in values)
    detail = wb["Art-Größe-Monat"]
    rows = [[c.value for c in r] for r in detail.iter_rows(min_row=2)]
    aal_60 = next(r for r in rows if r[0] == "Aal" and r[1] == "60–69" and r[2] == "Entnahme")
    assert aal_60[3 + 3] == 2 and aal_60[-1] == 2


def test_report_from_real_app_pdfs(fixtures, tmp_path):
    ds = a.Dataset()
    for f in sorted(fixtures.glob("*.pdf")):
        ds.add(parse_pdf(f))
    r = ar.build_report(ds, 2027, CREATED)
    assert (r.total_taken, r.total_released) == (54, 31)
    assert (sum(r.days_success), sum(r.days_fail)) == (79, 7)
    assert sum(s.total_taken + s.total_released for s in r.species) == 85
    assert ar.render_pdf(r, tmp_path / "r.pdf").stat().st_size > 5000


def test_pdf_remark_banner(tmp_path):
    pdf = ar.render_pdf(ar.build_report(_ds(), 2027, CREATED), tmp_path / "b.pdf", remark="BEISPIEL – fiktiv")
    with pdfplumber.open(pdf) as doc:
        assert "BEISPIEL – fiktiv" in doc.pages[0].extract_text()

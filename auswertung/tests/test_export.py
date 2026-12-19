from datetime import datetime

import openpyxl
import pytest

from fangauswertung import analysis as a
from fangauswertung.export import export_xlsx, safe_cell

from .conftest import make_list


@pytest.mark.parametrize("value,expected", [
    ("=HYPERLINK(\"http://x\")", "'=HYPERLINK(\"http://x\")"),
    ("+1", "'+1"), ("-1", "'-1"), ("@SUM(A1)", "'@SUM(A1)"),
    ("Hecht", "Hecht"), ("a\x00b\x07c", "abc"), (5, 5),
])
def test_safe_cell_neutralises_formulas(value, expected):
    assert safe_cell(value) == expected


def test_export_contains_sheets_and_safe_notes(tmp_path):
    fl = make_list("1", [("2027-04-03", "Langschede", "Sonstige", 20, False, "=1+1"),
                         ("2027-04-04", "Langschede", "Aal", 60, True)], name="=cmd|' /C calc'!A0")
    ds = a.Dataset()
    ds.add(fl)
    out = export_xlsx(a.apply_filter(ds, a.Filter()), tmp_path / "bericht")
    assert out.suffix == ".xlsx" and out.exists()
    wb = openpyxl.load_workbook(out)
    assert {"Kernaussagen", "Kennzahlen", "Monate", "Strecken", "Fischarten", "Fangbuch", "Prüfung",
            "Mitglieder", "Art x Strecke", "Art x Monat", "Größenklassen", "Wochentage"} <= set(wb.sheetnames)
    log = wb["Fangbuch"]
    values = [c.value for row in log.iter_rows() for c in row]
    assert "'=1+1" in values and "=1+1" not in values
    assert all(not (isinstance(v, str) and v.startswith("=")) for ws in wb for r in ws.iter_rows()
               for v in (c.value for c in r))
    assert log["A2"].value == datetime(2027, 4, 3)
    kpi = {r[0].value: r[1].value for r in wb["Kennzahlen"].iter_rows(min_row=2)}
    assert kpi["Fänge gesamt"] == 2 and kpi["Entnahmequote"] == 0.5

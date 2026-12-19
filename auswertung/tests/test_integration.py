"""Ende-zu-Ende: echte PDFs der App einlesen, auswerten, exportieren."""

import openpyxl

from fangauswertung import analysis as a
from fangauswertung.export import export_xlsx
from fangauswertung.parser import parse_pdf


def test_all_fixtures_end_to_end(fixtures, tmp_path):
    ds = a.Dataset()
    for pdf in sorted(fixtures.glob("*.pdf")):
        assert ds.add(parse_pdf(pdf)) == "neu"
    view = a.apply_filter(ds, a.Filter(year=2027))
    k = a.kpis(view)
    assert (k.lists, k.catches, k.lists_without_catch) == (4, 85, 1)
    assert sum(r.catches for r in a.by_stretch(view)) == 85
    assert sum(m.catches for m in a.by_month(view)) == 85
    issues = " ".join(i.message for i in a.plausibility(view))
    assert "Aland mit 250 cm" in issues
    out = export_xlsx(view, tmp_path / "x.xlsx")
    assert openpyxl.load_workbook(out)["Fangbuch"].max_row == 86

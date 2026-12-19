from datetime import date, datetime

import pytest

from fangauswertung import config, parser
from fangauswertung.models import ParseError


def test_sample_export_header_and_catches(fixtures):
    fl = parser.parse_pdf(fixtures / "sample_app_export.pdf")
    assert (fl.year, fl.name, fl.member_no) == (2027, "A", "1")
    assert fl.club == "ASV Fröndenberg/Ruhr e.V."
    assert fl.created_at == datetime(2026, 12, 19, 7, 50)
    assert len(fl.catches) == 7
    first = fl.catches[0]
    assert (first.date, first.stretch, first.species, first.length_cm, first.kept) == (
        date(2027, 1, 15), "Westicker Wehr", "Rotauge", 25, True)
    blauwal = [c for c in fl.catches if c.species == "Sonstige"][0]
    assert blauwal.note == "Blauwal" and blauwal.length_cm == 250 and not blauwal.kept
    assert all(c.member_key == "2027:1" for c in fl.catches)
    assert fl.warnings == []


def test_sample_export_days_and_overview(fixtures):
    fl = parser.parse_pdf(fixtures / "sample_app_export.pdf")
    assert fl.days_success == [2, 1] + [0] * 10
    assert fl.days_fail == [1] + [0] * 11
    assert fl.overview["Obergraben Schwitten"] == (0, 2)
    assert fl.overview["Langschede"] == (1, 1)
    assert set(fl.overview) == set(config.STRETCH_SHORT_NAMES)


def test_multi_page_catch_log(fixtures):
    fl = parser.parse_pdf(fixtures / "member_1002.pdf")
    assert len(fl.catches) == 70
    assert sum(fl.days_success) == len({c.date for c in fl.catches})
    assert fl.days_fail == [0, 1] + [0] * 10  # 11.11. hat Fänge und zählt daher als erfolgreich
    assert {c.species for c in fl.catches} >= {"Brasse (Brachse)", "Döbel", "Zander"}
    truncated = [c for c in fl.catches if c.note_truncated]
    assert len(truncated) == 1 and truncated[0].note.endswith("…")
    assert any("abgeschnitten" in w for w in fl.warnings)


def test_notes_with_formula_characters(fixtures):
    fl = parser.parse_pdf(fixtures / "member_1001.pdf")
    notes = {c.note for c in fl.catches}
    assert "Sonnenbarsch =1+1" in notes and "Kunstköder" in notes
    assert sum(c.kept for c in fl.catches) == 5


def test_empty_list(fixtures):
    fl = parser.parse_pdf(fixtures / "member_empty.pdf")
    assert fl.catches == [] and fl.days_fail[5] == 1 and fl.warnings == []


def test_rejects_non_pdf(tmp_path):
    f = tmp_path / "x.pdf"
    f.write_text("hallo")
    with pytest.raises(ParseError, match="Keine PDF"):
        parser.parse_pdf(f)


def test_rejects_missing_file(tmp_path):
    with pytest.raises(ParseError, match="nicht gefunden"):
        parser.parse_pdf(tmp_path / "fehlt.pdf")


def test_rejects_corrupt_pdf(tmp_path):
    f = tmp_path / "kaputt.pdf"
    f.write_bytes(b"%PDF-1.4\n" + b"\x00garbage" * 200)
    with pytest.raises(ParseError):
        parser.parse_pdf(f)


def test_rejects_foreign_pdf(tmp_path):
    content = b"BT /F1 12 Tf 50 700 Td (Rechnung Nr. 42) Tj ET"
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>",
            b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
            b"/Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    out = b"%PDF-1.4\n"
    offsets = []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % xref
    f = tmp_path / "fremd.pdf"
    f.write_bytes(out)
    with pytest.raises(ParseError, match="Kopfzeile"):
        parser.parse_pdf(f)


def test_rejects_oversized_file(fixtures, monkeypatch):
    monkeypatch.setattr(config, "MAX_PDF_BYTES", 1000)
    with pytest.raises(ParseError, match="zu groß"):
        parser.parse_pdf(fixtures / "sample_app_export.pdf")

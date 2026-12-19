from fangauswertung.__main__ import main


def test_cli_report_from_folder(fixtures, tmp_path):
    target = tmp_path / "neu" / "bericht.pdf"  # Ordner wird angelegt
    assert main(["prog", "--bericht", "2027", str(target), str(fixtures)]) == 0
    assert target.exists() and target.with_suffix(".xlsx").exists()


def test_cli_report_errors(fixtures, tmp_path, capsys):
    assert main(["prog", "--bericht", "abc", "x.pdf", str(fixtures)]) == 2
    bad = tmp_path / "kaputt.pdf"
    bad.write_text("nein")
    assert main(["prog", "--bericht", "2031", str(tmp_path / "x.pdf"), str(bad)]) == 1
    assert "kaputt.pdf" in capsys.readouterr().err


def test_cli_report_write_error(fixtures, tmp_path):
    blocker = tmp_path / "datei"
    blocker.write_text("x")  # Zielordner ist eine Datei → Schreibfehler
    assert main(["prog", "--bericht", "2027", str(blocker / "b.pdf"), str(fixtures)]) == 3

from datetime import datetime

from fangauswertung import analysis as a

from .conftest import make_list


def _dataset(*lists):
    ds = a.Dataset()
    for fl in lists:
        ds.add(fl)
    return ds


def _sample():
    l1 = make_list("1", [
        ("2027-04-03", "Westicker Wehr", "Aal", 62, True),
        ("2027-04-03", "Westicker Wehr", "Rotauge", 18, True),
        ("2027-05-14", "Langschede", "Barsch", 27, False),
    ], fail=[0, 0, 2] + [0] * 9)
    l2 = make_list("2", [("2027-04-10", "Langschede", "Aal", 80, False)])
    l3 = make_list("3", [], fail=[0] * 5 + [1] + [0] * 6)
    return _dataset(l1, l2, l3)


def test_kpis():
    k = a.kpis(a.apply_filter(_sample(), a.Filter()))
    assert (k.lists, k.lists_without_catch, k.catches, k.taken, k.released) == (3, 1, 4, 2, 2)
    assert (k.days_success, k.days_fail) == (3, 3)
    assert k.take_rate == 0.5 and k.success_rate == 0.5
    assert round(k.catches_per_day, 3) == round(4 / 6, 3)
    assert k.species_count == 3


def test_kpis_empty():
    k = a.kpis(a.apply_filter(a.Dataset(), a.Filter()))
    assert k.catches == 0 and k.take_rate is None and k.catches_per_day is None
    assert a.findings(a.apply_filter(a.Dataset(), a.Filter())) == ["Noch keine Fanglisten geladen."]


def test_by_month():
    months = a.by_month(a.apply_filter(_sample(), a.Filter()))
    april = months[3]
    assert (april.taken, april.released, april.days_success, april.anglers) == (2, 1, 2, 2)
    assert months[2].days_fail == 2 and months[2].catches_per_day == 0
    assert months[0].catches_per_day is None


def test_by_stretch_and_species_matrix():
    view = a.apply_filter(_sample(), a.Filter())
    rows = {r.stretch: r for r in a.by_stretch(view)}
    assert rows["Langschede"].catches == 2 and rows["Langschede"].anglers == 2
    assert rows["Obergraben Wickede"].catches == 0 and rows["Obergraben Wickede"].top_species == "–"
    names, stretches, matrix = a.species_by_stretch(view)
    assert names[0] == "Aal"  # Reihenfolge wie Papierliste
    assert matrix[0][stretches.index("Westicker Wehr")] == 1


def test_by_species_lengths():
    rows = {r.species: r for r in a.by_species(a.apply_filter(_sample(), a.Filter()))}
    aal = rows["Aal"]
    assert (aal.catches, aal.min_cm, aal.max_cm, aal.avg_cm, aal.median_cm, aal.take_rate) == (
        2, 62, 80, 71.0, 71.0, 0.5)


def test_size_classes_use_paper_bounds():
    labels, taken, released = a.size_classes(a.apply_filter(_sample(), a.Filter()), "Aal")
    assert labels[0] == "unter 35" and labels[-1] == "ab 100"
    assert taken[labels.index("60–69")] == 1 and released[labels.index("80–89")] == 1


def test_filter_by_stretch_species_member_year():
    ds = _sample()
    ds.add(make_list("1", [("2028-06-01", "Langschede", "Aal", 50, True)], year=2028))
    assert a.apply_filter(ds, a.Filter(year=2028)).catches[0].date.year == 2028
    v = a.apply_filter(ds, a.Filter(year=2027, stretches=frozenset({"Langschede"})))
    assert len(v.catches) == 2 and v.flt.restricts_catches
    v = a.apply_filter(ds, a.Filter(species=frozenset({"Aal"}), member_key="2027:1"))
    assert len(v.catches) == 1
    assert ds.years == [2027, 2028]


def test_weekday():
    rows = a.by_weekday(a.apply_filter(_sample(), a.Filter()))
    sat = dict((r[0], r) for r in rows)["Samstag"]  # 03.04.2027 und 10.04.2027 sind Samstage
    assert sat[1] == 3 and sat[2] == 2


def test_duplicate_submission_keeps_newest():
    old = make_list("7", [("2027-01-01", "Langschede", "Aal", 50, True)], created=datetime(2027, 6, 1),
                    source="/tmp/old.pdf")
    new = make_list("7", [("2027-01-01", "Langschede", "Aal", 50, True),
                          ("2027-02-01", "Langschede", "Aal", 55, True)], created=datetime(2027, 12, 1),
                    source="/tmp/new.pdf")
    ds = a.Dataset()
    assert ds.add(new) == "neu"
    assert ds.add(old) == "ignoriert"
    assert len(ds.lists["2027:7"].catches) == 2
    ds2 = a.Dataset()
    ds2.add(old)
    assert ds2.add(new) == "ersetzt" and len(ds2.lists["2027:7"].catches) == 2
    assert ds2.add(new) == "ignoriert"  # gleiche Datei erneut
    assert any("ersetzt" in m for m in ds2.log)


def test_member_rows_sorted_by_catches():
    rows = a.by_member(a.apply_filter(_sample(), a.Filter()))
    assert [r.member_no for r in rows] == ["1", "2", "3"]
    assert rows[0].success_rate == 0.5 and rows[2].catches == 0


def test_plausibility_checks():
    fl = make_list("9", [
        ("2027-03-01", "Langschede", "Rotauge", 80, True),
        ("2027-03-01", "Langschede", "Äsche", 40, True),
        ("2027-03-02", "Langschede", "Sonstige", 20, False, "Sonnenbarsch"),
    ])
    fl.warnings.append("Testwarnung")
    issues = a.plausibility(a.apply_filter(_dataset(fl, make_list("10", [])), a.Filter()))
    text = " | ".join(i.message for i in issues)
    assert "Rotauge mit 80 cm" in text
    assert "nur zurücksetzen" in text
    assert "Sonnenbarsch" in text
    assert "Testwarnung" in text
    assert "Leere Fangliste" in text


def test_findings_mentions_key_facts():
    text = "\n".join(a.findings(a.apply_filter(_sample(), a.Filter())))
    assert "3 Fanglisten ausgewertet, davon 1 ohne Fang" in text
    assert "Fangstärkster Monat: April" in text
    assert "Schwächster Monat (mit Angelaktivität): März" in text
    assert "Größter gemeldeter Fisch: Aal mit 80 cm" in text
    assert "Fische je Angeltag" in text


def test_findings_with_stretch_filter_omits_days():
    text = "\n".join(a.findings(a.apply_filter(_sample(), a.Filter(stretches=frozenset({"Langschede"})))))
    assert "Angeltage gemeldet" not in text


def test_fmt_num():
    assert a.fmt_num(0.987) == "0,99" and a.fmt_num(None) == "–"

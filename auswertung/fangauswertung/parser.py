"""Liest PDF-Fanglisten der ASV-Fangliste-App ein.

Ausgewertet werden die Textpositionen (nicht nur der Fließtext), weil die App
Tabellen mit festen Spalten erzeugt. Quelle der Einzelfänge ist das Fangbuch
am Ende des PDFs; Angeltage stammen aus der Tabelle "Angeltage", die Übersicht
dient zur Gegenprüfung.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import pdfplumber
from pdfminer.pdfparser import PDFSyntaxError

from . import config
from .models import Catch, FishingList, ParseError

log = logging.getLogger(__name__)

# Spaltenanfänge (pt) im Fangbuch, abgeleitet aus dem Layout der App (Rand 36 pt).
_LOG_COLUMNS = (
    ("date", 36.0), ("stretch", 94.0), ("species", 214.0), ("length", 309.0),
    ("cls", 349.0), ("disposition", 399.0), ("note", 461.0),
)

_RE_TITLE = re.compile(r"^Fangliste (\d{4}) · (.+)$")
_RE_PERSON = re.compile(r"^Name: (.*) · Mitgliedsnr\.: (.*?)(?: Erstellt: (\d{2}\.\d{2}\.\d{4} \d{2}:\d{2}))?$")
_RE_DATE = re.compile(r"^\d{2}\.\d{2}\.\d{4}$")
_RE_LENGTH = re.compile(r"^(\d{1,4}) cm$")
_RE_INT = re.compile(r"^\d{1,6}$")


@dataclass(frozen=True)
class _Word:
    x0: float
    x1: float
    text: str

    @property
    def center(self) -> float:
        return (self.x0 + self.x1) / 2


@dataclass
class _Line:
    page: int
    top: float
    words: list[_Word]

    @property
    def text(self) -> str:
        return " ".join(w.text for w in self.words)


def _read_lines(path: Path) -> list[_Line]:
    size = path.stat().st_size
    if size > config.MAX_PDF_BYTES:
        raise ParseError(f"Datei ist zu groß ({size // 1024} KB).")
    with path.open("rb") as fh:
        if fh.read(5) != b"%PDF-":
            raise ParseError("Keine PDF-Datei.")
    lines: list[_Line] = []
    try:
        with pdfplumber.open(path) as pdf:
            if len(pdf.pages) > config.MAX_PDF_PAGES:
                raise ParseError(f"Zu viele Seiten ({len(pdf.pages)}).")
            for page_no, page in enumerate(pdf.pages):
                words = page.extract_words(keep_blank_chars=False, x_tolerance=1.5, y_tolerance=2)
                lines.extend(_group_lines(page_no, words))
    except ParseError:
        raise
    except (PDFSyntaxError, ValueError, KeyError, TypeError, OSError) as exc:
        raise ParseError(f"PDF konnte nicht gelesen werden: {exc.__class__.__name__}") from exc
    except Exception as exc:  # noqa: BLE001 - beschädigte PDFs lösen unterschiedlichste Fehler aus
        log.exception("Unerwarteter Fehler beim Lesen von %s", path)
        raise ParseError(f"PDF konnte nicht gelesen werden: {exc.__class__.__name__}") from exc
    return lines


def _group_lines(page_no: int, words: list[dict]) -> list[_Line]:
    lines: list[_Line] = []
    for w in sorted(words, key=lambda w: (round(w["top"]), w["x0"])):
        word = _Word(float(w["x0"]), float(w["x1"]), str(w["text"]))
        if lines and abs(lines[-1].top - w["top"]) <= 2.0:
            lines[-1].words.append(word)
        else:
            lines.append(_Line(page_no, float(w["top"]), [word]))
    for line in lines:
        line.words.sort(key=lambda w: w.x0)
    return lines


def _to_int(text: str) -> int:
    return int(text) if _RE_INT.match(text) else 0


def _parse_header(lines: list[_Line], result: dict) -> None:
    for line in lines[:6]:
        text = line.text
        if (m := _RE_TITLE.match(text)) and "year" not in result:
            result["year"] = int(m.group(1))
            result["club"] = m.group(2).strip()
        elif (m := _RE_PERSON.match(text)) and "name" not in result:
            result["name"] = "" if m.group(1).strip() == "—" else m.group(1).strip()
            result["member_no"] = "" if m.group(2).strip() == "—" else m.group(2).strip()
            if m.group(3):
                result["created_at"] = datetime.strptime(m.group(3), "%d.%m.%Y %H:%M")


def _parse_days(lines: list[_Line], fl: FishingList) -> None:
    """Angeltage: Werte werden der nächstgelegenen Monatsspalte zugeordnet."""
    for i, line in enumerate(lines):
        if line.words and line.words[0].text == "Monat" and len(line.words) >= 14:
            centers = [w.center for w in line.words[1:14]]  # 12 Monate + Gesamt
            for row in lines[i + 1:i + 3]:
                label = row.text
                target = fl.days_success if label.startswith("erfolgreich") else (
                    fl.days_fail if label.startswith("ohne Erfolg") else None)
                if target is None:
                    continue
                for w in row.words:
                    if not _RE_INT.match(w.text):
                        continue
                    idx = min(range(13), key=lambda k: abs(centers[k] - w.center))
                    if idx < 12:  # Index 12 = Spalte "Gesamt"
                        target[idx] = int(w.text)
            return
    fl.warnings.append("Tabelle „Angeltage“ nicht gefunden.")


def _parse_overview(lines: list[_Line], fl: FishingList) -> None:
    titles = dict(config.STRETCH_TITLE_TO_SHORT)
    in_overview = False
    for line in lines:
        text = line.text
        if text.startswith("Übersicht"):
            in_overview = True
            continue
        if not in_overview:
            continue
        if text.startswith("Angeltage"):
            break
        nums = [w for w in line.words if _RE_INT.match(w.text)]
        if len(nums) >= 3:
            title = " ".join(w.text for w in line.words if w not in nums[-3:])
            short = titles.get(title, title)
            fl.overview[short] = (int(nums[-3].text), int(nums[-2].text))


def _column_of(word: _Word) -> str:
    name = _LOG_COLUMNS[0][0]
    for col, start in _LOG_COLUMNS:
        if word.x0 >= start:
            name = col
    return name


def _parse_catch_log(lines: list[_Line], fl: FishingList) -> None:
    started = False
    for line in lines:
        text = line.text
        if text.startswith("Fangbuch"):
            started = True
            continue
        if not started or not line.words or not _RE_DATE.match(line.words[0].text):
            continue
        if line.words[0].x0 > _LOG_COLUMNS[1][1]:
            continue
        cells: dict[str, list[str]] = {c: [] for c, _ in _LOG_COLUMNS}
        for w in line.words:
            cells[_column_of(w)].append(w.text)
        values = {k: " ".join(v).strip() for k, v in cells.items()}
        try:
            day = datetime.strptime(values["date"], "%d.%m.%Y").date()
        except ValueError:
            fl.warnings.append(f"Ungültiges Datum im Fangbuch: {values['date']}")
            continue
        m = _RE_LENGTH.match(values["length"])
        if not m or values["disposition"] not in ("entnommen", "zurück") or not values["species"]:
            fl.warnings.append(f"Fangbuch-Zeile nicht lesbar: {text}")
            continue
        note = values["note"]
        truncated = note.endswith("…")
        fl.catches.append(Catch(
            date=day,
            stretch=values["stretch"],
            species=values["species"],
            length_cm=int(m.group(1)),
            kept=values["disposition"] == "entnommen",
            note=note,
            note_truncated=truncated,
            member_key="",
        ))


def _validate(fl: FishingList) -> None:
    taken = sum(1 for c in fl.catches if c.kept)
    released = len(fl.catches) - taken
    ov_taken = sum(t for t, _ in fl.overview.values())
    ov_released = sum(r for _, r in fl.overview.values())
    if fl.overview and (taken, released) != (ov_taken, ov_released):
        fl.warnings.append(
            f"Fangbuch ({taken} entnommen / {released} zurück) weicht von der Übersicht "
            f"({ov_taken} / {ov_released}) ab.")
    success_days = len({c.date for c in fl.catches})
    if sum(fl.days_success) != success_days:
        fl.warnings.append(
            f"Erfolgreiche Angeltage laut Tabelle ({sum(fl.days_success)}) ≠ Fangtage im Fangbuch ({success_days}).")
    for c in fl.catches:
        if c.date.year != fl.year:
            fl.warnings.append(f"Fang vom {c.date:%d.%m.%Y} liegt nicht im Jahr {fl.year}.")
        if c.stretch not in config.STRETCH_SHORT_NAMES:
            fl.warnings.append(f"Unbekannte Strecke im Fangbuch: {c.stretch}")
        if c.species not in config.ALL_SPECIES:
            fl.warnings.append(f"Unbekannte Fischart im Fangbuch: {c.species}")
        if c.note_truncated:
            fl.warnings.append(f"Notiz vom {c.date:%d.%m.%Y} ({c.species}) ist im PDF abgeschnitten.")


def parse_pdf(path: str | Path) -> FishingList:
    """Liest eine PDF-Fangliste. Wirft ParseError, wenn die Datei nicht passt."""
    path = Path(path)
    if not path.is_file():
        raise ParseError("Datei nicht gefunden.")
    lines = _read_lines(path)
    header: dict = {}
    _parse_header(lines, header)
    if "year" not in header or "name" not in header:
        raise ParseError("Keine Fangliste der Fangliste-App (Kopfzeile fehlt).")
    fl = FishingList(
        source=path,
        year=header["year"],
        club=header["club"],
        name=header["name"],
        member_no=header["member_no"],
        created_at=header.get("created_at"),
    )
    _parse_overview(lines, fl)
    _parse_days(lines, fl)
    _parse_catch_log(lines, fl)
    fl.catches = [Catch(**{**c.__dict__, "member_key": fl.key}) for c in fl.catches]
    _validate(fl)
    return fl


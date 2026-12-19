"""Datenmodell der eingelesenen Fanglisten."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path


@dataclass(frozen=True)
class Catch:
    date: date
    stretch: str          # Kurzname der Strecke
    species: str
    length_cm: int
    kept: bool            # True = entnommen, False = zurückgesetzt
    note: str = ""
    note_truncated: bool = False
    member_key: str = ""  # Verweis auf FishingList.key

    @property
    def disposition(self) -> str:
        return "entnommen" if self.kept else "zurück"


@dataclass
class FishingList:
    source: Path
    year: int
    club: str
    name: str
    member_no: str
    created_at: datetime | None
    catches: list[Catch] = field(default_factory=list)
    days_success: list[int] = field(default_factory=lambda: [0] * 12)
    days_fail: list[int] = field(default_factory=lambda: [0] * 12)
    overview: dict[str, tuple[int, int]] = field(default_factory=dict)  # Strecke -> (entnommen, zurück)
    warnings: list[str] = field(default_factory=list)

    @property
    def key(self) -> str:
        """Eindeutiger Schlüssel eines Mitglieds je Jahr (Mitgliedsnr., sonst Name)."""
        ident = (self.member_no or self.name or self.source.stem).strip().casefold()
        return f"{self.year}:{ident}"

    @property
    def label(self) -> str:
        if self.member_no and self.name:
            return f"{self.name} ({self.member_no})"
        return self.name or self.member_no or self.source.name

    @property
    def fishing_days(self) -> int:
        return sum(self.days_success) + sum(self.days_fail)


class ParseError(Exception):
    """Die Datei ist keine lesbare Fangliste der App."""

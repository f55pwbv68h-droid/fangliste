from datetime import date, datetime
from pathlib import Path

import pytest

from fangauswertung.models import Catch, FishingList

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixtures() -> Path:
    return FIXTURES


def make_list(member_no: str, catches: list[tuple], *, year: int = 2027, name: str | None = None,
              created: datetime | None = datetime(2027, 12, 1, 12, 0), success=None, fail=None,
              source: str | None = None) -> FishingList:
    """catches: (iso-Datum, Strecke, Art, Länge, entnommen[, Notiz])"""
    fl = FishingList(source=Path(source or f"/tmp/{member_no}.pdf"), year=year, club="ASV",
                     name=name or f"Mitglied {member_no}", member_no=member_no, created_at=created)
    for c in catches:
        d, stretch, species, length, kept, *note = c
        fl.catches.append(Catch(date.fromisoformat(d), stretch, species, length, kept,
                                note[0] if note else "", member_key=fl.key))
    fl.days_success = list(success) if success else [0] * 12
    fl.days_fail = list(fail) if fail else [0] * 12
    if success is None:
        for day in {c.date for c in fl.catches}:
            fl.days_success[day.month - 1] += 1
    return fl

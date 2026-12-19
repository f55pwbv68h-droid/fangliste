"""Auswertungen über alle eingelesenen Fanglisten (reine Funktionen, GUI-unabhängig)."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from statistics import mean, median

from . import config
from .models import Catch, FishingList

# ---------------------------------------------------------------------------
# Datenbestand und Filter
# ---------------------------------------------------------------------------

@dataclass
class Dataset:
    """Alle importierten Listen; doppelte Abgaben eines Mitglieds werden ersetzt."""

    lists: dict[str, FishingList] = field(default_factory=dict)
    log: list[str] = field(default_factory=list)

    def add(self, fl: FishingList) -> str:
        """Fügt eine Liste hinzu. Rückgabe: 'neu', 'ersetzt' oder 'ignoriert'."""
        existing = self.lists.get(fl.key)
        if existing is None:
            self.lists[fl.key] = fl
            return "neu"
        if existing.source.resolve() == fl.source.resolve():
            return "ignoriert"
        if _is_newer(fl, existing):
            self.log.append(f"{fl.label}: neuere Abgabe {fl.source.name} ersetzt {existing.source.name}.")
            self.lists[fl.key] = fl
            return "ersetzt"
        self.log.append(f"{fl.label}: {fl.source.name} ist nicht neuer als {existing.source.name} – ignoriert.")
        return "ignoriert"

    def remove(self, key: str) -> None:
        self.lists.pop(key, None)

    def clear(self) -> None:
        self.lists.clear()
        self.log.clear()

    @property
    def years(self) -> list[int]:
        return sorted({fl.year for fl in self.lists.values()})


def _is_newer(candidate: FishingList, existing: FishingList) -> bool:
    if candidate.created_at is None:
        return False
    return existing.created_at is None or candidate.created_at > existing.created_at


@dataclass(frozen=True)
class Filter:
    year: int | None = None
    stretches: frozenset[str] = frozenset()   # leer = alle
    species: frozenset[str] = frozenset()     # leer = alle
    member_key: str | None = None

    @property
    def restricts_catches(self) -> bool:
        """Strecken-/Artfilter lassen sich nicht auf Angeltage anwenden."""
        return bool(self.stretches or self.species)


@dataclass
class View:
    """Gefilterter Ausschnitt, auf dem alle Auswertungen arbeiten."""

    lists: list[FishingList]
    catches: list[Catch]
    flt: Filter


def apply_filter(ds: Dataset, flt: Filter) -> View:
    lists = [fl for fl in ds.lists.values()
             if (flt.year is None or fl.year == flt.year)
             and (flt.member_key is None or fl.key == flt.member_key)]
    lists.sort(key=lambda fl: (fl.year, fl.label.casefold()))
    catches = [c for fl in lists for c in fl.catches
               if (not flt.stretches or c.stretch in flt.stretches)
               and (not flt.species or c.species in flt.species)]
    catches.sort(key=lambda c: (c.date, c.member_key))
    return View(lists, catches, flt)


# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------

def _ratio(a: float, b: float) -> float | None:
    return a / b if b else None


def order_names(names, reference: tuple[str, ...]) -> list[str]:
    ref = {n: i for i, n in enumerate(reference)}
    return sorted(names, key=lambda n: (ref.get(n, len(ref)), n))


# ---------------------------------------------------------------------------
# Kennzahlen
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Kpis:
    lists: int
    lists_without_catch: int
    catches: int
    taken: int
    released: int
    days_success: int
    days_fail: int
    take_rate: float | None
    success_rate: float | None
    catches_per_day: float | None
    catches_per_member: float | None
    species_count: int


def kpis(view: View) -> Kpis:
    taken = sum(c.kept for c in view.catches)
    ds = sum(sum(fl.days_success) for fl in view.lists)
    df = sum(sum(fl.days_fail) for fl in view.lists)
    members_with = {c.member_key for c in view.catches}
    return Kpis(
        lists=len(view.lists),
        lists_without_catch=sum(1 for fl in view.lists if fl.key not in members_with),
        catches=len(view.catches),
        taken=taken,
        released=len(view.catches) - taken,
        days_success=ds,
        days_fail=df,
        take_rate=_ratio(taken, len(view.catches)),
        success_rate=_ratio(ds, ds + df),
        catches_per_day=_ratio(len(view.catches), ds + df),
        catches_per_member=_ratio(len(view.catches), len(view.lists)),
        species_count=len({c.species for c in view.catches}),
    )


# ---------------------------------------------------------------------------
# Zeit
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class MonthRow:
    month: int  # 1..12
    taken: int
    released: int
    days_success: int
    days_fail: int
    anglers: int  # Mitglieder mit mindestens einem Angeltag im Monat

    @property
    def catches(self) -> int:
        return self.taken + self.released

    @property
    def days(self) -> int:
        return self.days_success + self.days_fail

    @property
    def catches_per_day(self) -> float | None:
        return _ratio(self.catches, self.days)


def by_month(view: View) -> list[MonthRow]:
    rows = []
    for m in range(12):
        cs = [c for c in view.catches if c.date.month == m + 1]
        taken = sum(c.kept for c in cs)
        rows.append(MonthRow(
            month=m + 1,
            taken=taken,
            released=len(cs) - taken,
            days_success=sum(fl.days_success[m] for fl in view.lists),
            days_fail=sum(fl.days_fail[m] for fl in view.lists),
            anglers=sum(1 for fl in view.lists if fl.days_success[m] + fl.days_fail[m] > 0),
        ))
    return rows


def by_weekday(view: View) -> list[tuple[str, int, int]]:
    """(Wochentag, Fänge, Fangtage). Fangtage = verschiedene Tage je Mitglied mit Fang."""
    catches = Counter(c.date.weekday() for c in view.catches)
    days = Counter(day.weekday() for _, day in {(c.member_key, c.date) for c in view.catches})
    return [(config.WEEKDAYS[i], catches[i], days[i]) for i in range(7)]


def species_by_month(view: View) -> tuple[list[str], list[list[int]]]:
    names = order_names({c.species for c in view.catches}, config.ALL_SPECIES)
    matrix = [[0] * 12 for _ in names]
    idx = {n: i for i, n in enumerate(names)}
    for c in view.catches:
        matrix[idx[c.species]][c.date.month - 1] += 1
    return names, matrix


# ---------------------------------------------------------------------------
# Ort
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class StretchRow:
    stretch: str
    taken: int
    released: int
    anglers: int
    species: int
    top_species: str

    @property
    def catches(self) -> int:
        return self.taken + self.released


def by_stretch(view: View) -> list[StretchRow]:
    names = set(config.STRETCH_SHORT_NAMES) | {c.stretch for c in view.catches}
    if view.flt.stretches:
        names &= set(view.flt.stretches)
    rows = []
    for s in order_names(names, config.STRETCH_SHORT_NAMES):
        cs = [c for c in view.catches if c.stretch == s]
        taken = sum(c.kept for c in cs)
        top = Counter(c.species for c in cs).most_common(1)
        rows.append(StretchRow(s, taken, len(cs) - taken, len({c.member_key for c in cs}),
                               len({c.species for c in cs}), top[0][0] if top else "–"))
    return rows


def species_by_stretch(view: View) -> tuple[list[str], list[str], list[list[int]]]:
    """(Arten, Strecken, Matrix[Art][Strecke])."""
    stretches = [r.stretch for r in by_stretch(view)]
    names = order_names({c.species for c in view.catches}, config.ALL_SPECIES)
    sidx = {s: i for i, s in enumerate(stretches)}
    nidx = {n: i for i, n in enumerate(names)}
    matrix = [[0] * len(stretches) for _ in names]
    for c in view.catches:
        if c.stretch in sidx:
            matrix[nidx[c.species]][sidx[c.stretch]] += 1
    return names, stretches, matrix


# ---------------------------------------------------------------------------
# Fischarten
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SpeciesRow:
    species: str
    taken: int
    released: int
    min_cm: int
    avg_cm: float
    median_cm: float
    max_cm: int
    anglers: int

    @property
    def catches(self) -> int:
        return self.taken + self.released

    @property
    def take_rate(self) -> float | None:
        return _ratio(self.taken, self.catches)


def by_species(view: View) -> list[SpeciesRow]:
    groups: dict[str, list[Catch]] = defaultdict(list)
    for c in view.catches:
        groups[c.species].append(c)
    rows = []
    for name, cs in groups.items():
        lengths = [c.length_cm for c in cs]
        taken = sum(c.kept for c in cs)
        rows.append(SpeciesRow(name, taken, len(cs) - taken, min(lengths), round(mean(lengths), 1),
                               float(median(lengths)), max(lengths), len({c.member_key for c in cs})))
    rows.sort(key=lambda r: (-r.catches, r.species))
    return rows


def size_classes(view: View, species: str) -> tuple[list[str], list[int], list[int]]:
    """Größenklassen wie auf der Papierliste: (Beschriftungen, entnommen, zurück)."""
    bounds = config.class_bounds(species)
    labels = config.class_labels(bounds)
    taken = [0] * len(labels)
    released = [0] * len(labels)
    for c in view.catches:
        if c.species == species:
            (taken if c.kept else released)[config.class_index(bounds, c.length_cm)] += 1
    return labels, taken, released


# ---------------------------------------------------------------------------
# Mitglieder
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class MemberRow:
    key: str
    name: str
    member_no: str
    year: int
    taken: int
    released: int
    days_success: int
    days_fail: int
    top_species: str
    source: str
    warnings: int

    @property
    def catches(self) -> int:
        return self.taken + self.released

    @property
    def success_rate(self) -> float | None:
        return _ratio(self.days_success, self.days_success + self.days_fail)


def by_member(view: View) -> list[MemberRow]:
    per: dict[str, list[Catch]] = defaultdict(list)
    for c in view.catches:
        per[c.member_key].append(c)
    rows = []
    for fl in view.lists:
        cs = per.get(fl.key, [])
        taken = sum(c.kept for c in cs)
        top = Counter(c.species for c in cs).most_common(1)
        rows.append(MemberRow(fl.key, fl.name, fl.member_no, fl.year, taken, len(cs) - taken,
                              sum(fl.days_success), sum(fl.days_fail), top[0][0] if top else "–",
                              fl.source.name, len(fl.warnings)))
    rows.sort(key=lambda r: (-r.catches, r.name.casefold()))
    return rows


# ---------------------------------------------------------------------------
# Prüfungen und Kernaussagen
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Issue:
    severity: str   # "Hinweis" | "Warnung"
    member: str
    message: str


def plausibility(view: View) -> list[Issue]:
    issues: list[Issue] = []
    labels = {fl.key: fl.label for fl in view.lists}
    for fl in view.lists:
        for w in fl.warnings:
            issues.append(Issue("Warnung", fl.label, w))
        if not fl.catches and fl.fishing_days == 0:
            issues.append(Issue("Hinweis", fl.label, "Leere Fangliste (keine Fänge, keine Angeltage)."))
    for c in view.catches:
        who = labels.get(c.member_key, c.member_key)
        limit = config.PLAUSIBLE_MAX_CM.get(c.species)
        if limit and c.length_cm > limit:
            issues.append(Issue("Warnung", who,
                                f"{c.species} mit {c.length_cm} cm am {c.date:%d.%m.%Y} ist ungewöhnlich groß "
                                f"(Prüfgrenze {limit} cm)."))
        if c.species in config.RELEASE_ONLY_SPECIES and c.kept:
            issues.append(Issue("Warnung", who,
                                f"{c.species} am {c.date:%d.%m.%Y} als entnommen gemeldet (nur zurücksetzen)."))
        if c.species == "Sonstige":
            issues.append(Issue("Hinweis", who,
                                f"„Sonstige“ am {c.date:%d.%m.%Y}: {c.note or 'ohne Angabe'} – Art prüfen."))
    return issues


def _fmt_pct(v: float | None) -> str:
    return "–" if v is None else f"{v * 100:.0f} %"


def fmt_num(v: float | None, digits: int = 2) -> str:
    """Zahl im deutschen Format, '–' für fehlende Werte."""
    return "–" if v is None else f"{v:.{digits}f}".replace(".", ",")


def findings(view: View) -> list[str]:
    """Kernaussagen in Klartext, z. B. für den Bericht zur Jahreshauptversammlung."""
    k = kpis(view)
    out: list[str] = []
    if not view.lists:
        return ["Noch keine Fanglisten geladen."]
    out.append(f"{k.lists} Fanglisten ausgewertet, davon {k.lists_without_catch} ohne Fang.")
    out.append(f"{k.catches} Fänge: {k.taken} entnommen, {k.released} zurückgesetzt "
               f"(Entnahmequote {_fmt_pct(k.take_rate)}).")
    if not view.flt.restricts_catches and k.catches_per_day is not None:
        out.append(f"{k.days_success + k.days_fail} Angeltage gemeldet, davon {_fmt_pct(k.success_rate)} "
                   f"erfolgreich; im Schnitt {fmt_num(k.catches_per_day)} Fische je Angeltag.")
    species = by_species(view)
    if species:
        top = ", ".join(f"{r.species} ({r.catches})" for r in species[:3])
        out.append(f"Häufigste Arten: {top}.")
    months = by_month(view)
    with_catch = [m for m in months if m.catches]
    if with_catch:
        best = max(with_catch, key=lambda m: m.catches)
        out.append(f"Fangstärkster Monat: {config.MONTHS[best.month - 1]} mit {best.catches} Fängen.")
        active = [m for m in months if m.days > 0] if not view.flt.restricts_catches else with_catch
        if len(active) > 1:
            worst = min(active, key=lambda m: (m.catches_per_day if m.days and not view.flt.restricts_catches
                                               else m.catches, m.catches))
            extra = (f" ({worst.catches} Fänge an {worst.days} Angeltagen)"
                     if worst.days and not view.flt.restricts_catches else f" ({worst.catches} Fänge)")
            out.append(f"Schwächster Monat (mit Angelaktivität): {config.MONTHS[worst.month - 1]}{extra}.")
        idle = [config.MONTHS_SHORT[m.month - 1] for m in months if m.catches == 0]
        if idle:
            out.append(f"Monate ohne Fang: {', '.join(idle)}.")
    stretches = by_stretch(view)
    if any(s.catches for s in stretches):
        best_s = max(stretches, key=lambda s: s.catches)
        worst_s = min(stretches, key=lambda s: s.catches)
        out.append(f"Ergiebigste Strecke: {best_s.stretch} ({best_s.catches} Fänge, meist {best_s.top_species}).")
        out.append(f"Wenigste Fänge: {worst_s.stretch} ({worst_s.catches}).")
    big = max(view.catches, key=lambda c: c.length_cm, default=None)
    if big:
        name = f"{big.species} ({big.note})" if big.species == "Sonstige" and big.note else big.species
        out.append(f"Größter gemeldeter Fisch: {name} mit {big.length_cm} cm ({big.date:%d.%m.%Y}, "
                   f"{big.stretch}).")
    n_issues = sum(1 for i in plausibility(view) if i.severity == "Warnung")
    if n_issues:
        out.append(f"{n_issues} Auffälligkeiten zur Prüfung – siehe Reiter „Prüfung“.")
    return out

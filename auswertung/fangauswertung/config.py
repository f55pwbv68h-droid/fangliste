"""Fachliche Stammdaten. Spiegeln die Konfiguration der Fangliste-App (index.html)."""

from __future__ import annotations

from types import MappingProxyType

APP_NAME = "Fangauswertung"

# Strecken: Kurzname (Fangbuch) -> Langname (Übersicht/Streckenblöcke)
STRETCHES: tuple[tuple[str, str], ...] = (
    ("Westicker Wehr", "Oberhalb Westicker Wehr (großes Wehr, Cosack’s Wehr)"),
    ("Zwischen den Wehren", "Zwischen Westicker Wehr und Dachwehr (kleines Wehr)"),
    ("Dachwehr–Schlagstück", "Dachwehr bis Ende der Angelstrecke am Schlagstück"),
    ("Obergraben Schwitten", "Obergraben Schwitten/Fröndenberg"),
    ("Obergraben Wickede", "Obergraben Wickede"),
    ("Langschede", "Langschede"),
)
STRETCH_SHORT_NAMES: tuple[str, ...] = tuple(s for s, _ in STRETCHES)
STRETCH_TITLE_TO_SHORT = MappingProxyType({t: s for s, t in STRETCHES})

# Klassengrenzen in cm (wie Papierliste/App)
FIXED_SPECIES_BOUNDS = MappingProxyType({
    "Aal": (35, 50, 60, 70, 80, 90, 100),
    "Barsch": (10, 20, 25, 30, 35, 40, 45),
    "Bachforelle": (15, 30, 40, 50, 60, 70),
    "Karpfen": (35, 45, 55, 65, 75, 85),
    "Rotauge": (10, 20, 25, 30, 35, 40),
    "Äsche": (10, 20, 30, 35, 40, 45, 50),
})
OTHER_BOUNDS: tuple[int, ...] = (20, 30, 40, 50, 60, 70)
RELEASE_ONLY_SPECIES = frozenset({"Äsche"})

OTHER_SPECIES: tuple[str, ...] = (
    "Aland", "Barbe", "Brasse (Brachse)", "Döbel", "Giebel", "Gründling", "Güster", "Hasel",
    "Hecht", "Karausche", "Kaulbarsch", "Nase", "Quappe (Rutte)", "Rapfen", "Regenbogenforelle",
    "Rotfeder", "Schleie", "Ukelei", "Wels", "Zander", "Sonstige",
)
ALL_SPECIES: tuple[str, ...] = tuple(FIXED_SPECIES_BOUNDS) + OTHER_SPECIES

# Heuristische Obergrenzen (cm) für die Plausibilitätsprüfung. Keine Rechtsgrundlage,
# nur ein Hinweis "bitte prüfen" – vom Vorstand anpassbar.
PLAUSIBLE_MAX_CM = MappingProxyType({
    "Aal": 130, "Barsch": 55, "Bachforelle": 85, "Karpfen": 110, "Rotauge": 45, "Äsche": 60,
    "Aland": 75, "Barbe": 95, "Brasse (Brachse)": 85, "Döbel": 75, "Giebel": 45, "Gründling": 20,
    "Güster": 40, "Hasel": 35, "Hecht": 140, "Karausche": 50, "Kaulbarsch": 25, "Nase": 55,
    "Quappe (Rutte)": 90, "Rapfen": 110, "Regenbogenforelle": 90, "Rotfeder": 45, "Schleie": 65,
    "Ukelei": 25, "Wels": 250, "Zander": 115,
})

MONTHS: tuple[str, ...] = (
    "Januar", "Februar", "März", "April", "Mai", "Juni",
    "Juli", "August", "September", "Oktober", "November", "Dezember",
)
MONTHS_SHORT: tuple[str, ...] = tuple(m[:3] for m in MONTHS)
WEEKDAYS: tuple[str, ...] = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")

# Schutzgrenzen beim Einlesen nicht vertrauenswürdiger Dateien
MAX_PDF_BYTES = 15 * 1024 * 1024
MAX_PDF_PAGES = 200


def class_bounds(species: str) -> tuple[int, ...]:
    """Klassengrenzen einer Art; unbekannte Arten nutzen die Standardklassen."""
    return FIXED_SPECIES_BOUNDS.get(species, OTHER_BOUNDS)


def class_labels(bounds: tuple[int, ...]) -> list[str]:
    labels = [f"unter {bounds[0]}"]
    labels += [f"{bounds[i]}–{bounds[i + 1] - 1}" for i in range(len(bounds) - 1)]
    labels.append(f"ab {bounds[-1]}")
    return labels


def class_index(bounds: tuple[int, ...], length_cm: int) -> int:
    idx = 0
    while idx < len(bounds) and length_cm >= bounds[idx]:
        idx += 1
    return idx

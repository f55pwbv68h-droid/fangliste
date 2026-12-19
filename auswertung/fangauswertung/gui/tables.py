"""Hilfen für sortierbare Tabellen."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidget, QTableWidgetItem


class _Item(QTableWidgetItem):
    """Sortiert nach dem hinterlegten Rohwert statt nach dem angezeigten Text."""

    def __lt__(self, other: QTableWidgetItem) -> bool:
        a = self.data(Qt.UserRole)
        b = other.data(Qt.UserRole)
        if a is None or b is None or type(a) is not type(b):
            return str(a if a is not None else "") < str(b if b is not None else "")
        return a < b


def display(value) -> str:
    if value is None:
        return "–"
    if isinstance(value, float):
        return f"{value:.2f}".replace(".", ",")
    if isinstance(value, date):
        return value.strftime("%d.%m.%Y")
    return str(value)


def make_table(parent=None) -> QTableWidget:
    t = QTableWidget(parent)
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setSelectionBehavior(QAbstractItemView.SelectRows)
    t.setAlternatingRowColors(True)
    t.verticalHeader().setVisible(False)
    t.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
    t.horizontalHeader().setStretchLastSection(True)
    return t


def fill_table(t: QTableWidget, header: Sequence[str], rows: Sequence[Sequence], *,
               percent_cols: Sequence[int] = (), heat: bool = False, keys: Sequence | None = None) -> None:
    """Füllt eine Tabelle. heat=True färbt Zahlenzellen von hell nach dunkel (eine Farbe)."""
    t.setSortingEnabled(False)
    t.clear()
    t.setColumnCount(len(header))
    t.setHorizontalHeaderLabels(list(header))
    t.setRowCount(len(rows))
    peak = max((v for r in rows for v in r[1:-1] if isinstance(v, int)), default=0) if heat else 0
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            text = (f"{value * 100:.0f} %" if c in percent_cols and isinstance(value, float)
                    else display(value))
            item = _Item(text)
            item.setData(Qt.UserRole, value if value is not None else -1)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            if heat and c > 0 and isinstance(value, int) and peak and c < len(row) - 1:
                share = value / peak
                if value == 0:
                    item.setForeground(QColor("#b0b0b0"))
                else:
                    light, dark = (231, 240, 251), (24, 84, 160)
                    rgb = [round(lo + (hi - lo) * share) for lo, hi in zip(light, dark, strict=True)]
                    item.setBackground(QColor(*rgb))
                    item.setForeground(QColor("#ffffff" if share > 0.55 else "#191919"))
            if keys is not None and c == 0:
                item.setData(Qt.UserRole + 1, keys[r])
            t.setItem(r, c, item)
    t.resizeColumnsToContents()
    t.setSortingEnabled(True)

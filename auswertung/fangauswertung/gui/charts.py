"""Matplotlib-Diagramme für die Qt-Oberfläche (statisch, Werte stehen zusätzlich in Tabellen)."""

from __future__ import annotations

from collections.abc import Sequence

import matplotlib

matplotlib.use("QtAgg")

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg  # noqa: E402
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

# Feste Farbzuordnung je Bedeutung (validierte Referenzpalette, Slots 1–2)
COLOR_TAKEN = "#257de0"      # entnommen / erfolgreich
COLOR_RELEASED = "#f47230"   # zurück / ohne Erfolg
COLOR_SINGLE = "#257de0"
TEXT = "#191919"
TEXT_MUTED = "#666666"
GRID = "#e5e5e5"


class ChartCanvas(FigureCanvasQTAgg):
    def __init__(self, parent=None, height: float = 3.2):
        self.figure = Figure(figsize=(6, height), dpi=100, layout="constrained")
        self.figure.set_facecolor("#ffffff")
        super().__init__(self.figure)
        self.setParent(parent)
        self.setMinimumHeight(int(height * 80))

    # -- Grundgerüst --------------------------------------------------------
    def _axes(self, title: str):
        self.figure.clear()
        ax = self.figure.add_subplot(111)
        ax.set_title(title, loc="left", fontsize=11, color=TEXT, fontweight="bold")
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(colors=TEXT_MUTED, labelsize=8, length=0)
        ax.set_axisbelow(True)
        return ax

    def _empty(self, ax) -> None:
        ax.text(0.5, 0.5, "Keine Daten", ha="center", va="center", color=TEXT_MUTED, transform=ax.transAxes)
        ax.set_xticks([])
        ax.set_yticks([])

    @staticmethod
    def _decimal_comma(axis) -> None:
        """Zahlenachse im deutschen Format (Dezimalkomma)."""
        axis.set_major_formatter(FuncFormatter(lambda v, _pos: f"{v:g}".replace(".", ",")))

    # -- Diagrammtypen ------------------------------------------------------
    def stacked_bars(self, title: str, categories: Sequence[str], series: Sequence[tuple[str, Sequence[float], str]],
                     horizontal: bool = False) -> None:
        """Gestapelte Balken; series = [(Name, Werte, Farbe), ...]."""
        ax = self._axes(title)
        totals = [sum(v[i] for _, v, _ in series) for i in range(len(categories))]
        if not categories or not any(totals):
            self._empty(ax)
            self.draw_idle()
            return
        pos = list(range(len(categories)))
        base = [0.0] * len(categories)
        for name, values, color in series:
            kw = dict(color=color, label=name, edgecolor="#ffffff", linewidth=1.5)
            if horizontal:
                ax.barh(pos, values, left=base, height=0.6, **kw)
            else:
                ax.bar(pos, values, bottom=base, width=0.6, **kw)
            base = [b + v for b, v in zip(base, values, strict=True)]
        for p, t in zip(pos, totals, strict=True):
            if t:
                if horizontal:
                    ax.text(t, p, f" {t:g}", va="center", fontsize=8, color=TEXT)
                else:
                    ax.text(p, t, f"{t:g}", ha="center", va="bottom", fontsize=8, color=TEXT)
        if horizontal:
            ax.set_yticks(pos, categories)
            ax.invert_yaxis()
            ax.xaxis.grid(True, color=GRID, linewidth=0.8)
            ax.spines["bottom"].set_visible(False)
            ax.spines["left"].set_color(GRID)
            ax.spines["left"].set_visible(True)
        else:
            ax.set_xticks(pos, categories)
            ax.yaxis.grid(True, color=GRID, linewidth=0.8)
        if len(series) > 1:
            # Legende oberhalb der Zeichenfläche, damit sie keine Balken verdeckt
            ax.legend(frameon=False, fontsize=8, loc="lower right", bbox_to_anchor=(1.0, 1.0),
                      ncols=len(series), labelcolor=TEXT)
        self._decimal_comma(ax.xaxis if horizontal else ax.yaxis)
        self.draw_idle()

    def bars(self, title: str, categories: Sequence[str], values: Sequence[float | None], fmt: str = "{:g}") -> None:
        ax = self._axes(title)
        clean = [v or 0 for v in values]
        if not categories or not any(clean):
            self._empty(ax)
            self.draw_idle()
            return
        pos = list(range(len(categories)))
        ax.bar(pos, clean, width=0.6, color=COLOR_SINGLE)
        for p, v in zip(pos, values, strict=True):
            if v:
                ax.text(p, v, fmt.format(v).replace(".", ","), ha="center", va="bottom", fontsize=8, color=TEXT)
        ax.set_xticks(pos, categories)
        ax.yaxis.grid(True, color=GRID, linewidth=0.8)
        self._decimal_comma(ax.yaxis)
        self.draw_idle()

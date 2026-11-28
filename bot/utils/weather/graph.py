from io import BytesIO
from typing import Dict, List

import matplotlib

matplotlib.use("Agg")  # ! No GUI backend on the server, must be before pyplot

import numpy as np
import matplotlib.pyplot as plt
from aiogram.utils.i18n import gettext as _


def get_generated_temp_graph_image(
    max_temps: Dict[str, int], min_temps: Dict[str, int]
) -> bytes:
    """Returns PNG bytes of the generated temperature graph."""
    figure = plt.figure()
    try:
        ax = figure.add_subplot(1, 1, 1)

        plot_lines_with_points(ax, max_temps.values(), "red", _("Day"))
        annotate_points(ax, list(max_temps.values()))

        plot_lines_with_points(ax, min_temps.values(), "blue", _("Night"))
        annotate_points(ax, list(min_temps.values()))

        ax.get_yaxis().set_visible(False)
        ax.set_xticks(
            np.arange(len(max_temps)),
            max_temps.keys(),
            rotation=45 if len(max_temps) == 7 else 90,
        )
        remove_border_lines(ax)

        ax.legend()
        image = BytesIO()
        figure.savefig(image, format="png", bbox_inches="tight")
        return image.getvalue()
    finally:
        plt.close(figure)  # * otherwise every figure stays in memory


def plot_lines_with_points(
    ax: plt.Axes, temps: List[int], color: str, label: str
) -> None:
    """Plots lines with points on the graph."""
    ax.plot(list(temps), "-o", color=color, label=label)


def annotate_points(ax: plt.Axes, temps: List[int]) -> None:
    """Annotates points on the graph."""
    for index, num in enumerate(temps):
        symbol = "+" if num > 0 else ""
        ax.annotate(
            f"{symbol}{num}°",
            (index, num),
            xytext=(3, 3),
            textcoords="offset points",
        )


def remove_border_lines(ax: plt.Axes) -> None:
    """Removes border lines from the graph."""
    for side in ("top", "right", "bottom", "left"):
        ax.spines[side].set_visible(False)

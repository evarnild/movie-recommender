"""The accuracy-versus-diversity figure and its PNG writer (I/O layer).

The figure is built on a bare `Figure` with an Agg canvas, never through `pyplot`,
so no global state, no window and nothing to close. `save_figure` is the only
function that writes a file.
"""

from collections.abc import Sequence
from pathlib import Path

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from movie_recommender.metrics import Metrics

FIGSIZE = (7, 5)  # inches; with DPI this fixes the PNG size
DPI = 150


def plot_tradeoff(rows: Sequence[tuple[str, float, Metrics]], *, k: int) -> Figure:
    """Recall@k (y) against intra-list diversity (x), one line per similarity.

    `rows` are `(similarity name, lambda, Metrics)`; each line follows the order of its
    rows, with a marker per lambda annotated with the lambda and the coverage in percent.
    """
    if not rows:
        raise ValueError("no rows")
    groups: dict[str, list[tuple[float, Metrics]]] = {}
    for name, lam, m in rows:
        groups.setdefault(name, []).append((lam, m))
    figure = Figure(figsize=FIGSIZE)
    FigureCanvasAgg(figure)
    axes = figure.add_subplot()
    for name, group in groups.items():
        xs = [m.diversity for _, m in group]
        ys = [m.recall for _, m in group]
        axes.plot(xs, ys, marker="o", label=name)
        for (lam, m), x, y in zip(group, xs, ys, strict=True):
            axes.annotate(
                f"λ = {lam:.1f}, {100 * m.coverage:.1f}%",
                (x, y),
                textcoords="offset points",
                xytext=(5, 5),
                fontsize=7,
            )
    axes.set_xlabel("Intra-list diversity (mean pairwise genre distance)")
    axes.set_ylabel(f"Recall@{k}")
    axes.set_title(f"Accuracy versus diversity (validation, k = {k}); labels: lambda, coverage")
    axes.grid(alpha=0.3)
    axes.legend(title="similarity")
    figure.tight_layout()
    return figure


def save_figure(figure: Figure, path: Path) -> None:
    """Write `figure` as a PNG (dpi 150), creating the parent folder."""
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, format="png", dpi=DPI)

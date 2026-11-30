import struct

import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg

from movie_recommender.metrics import Metrics
from movie_recommender.plots import plot_tradeoff, save_figure

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def _m(recall, diversity, coverage):
    return Metrics(
        recall=recall,
        ndcg=0.5,
        mrr=0.4,
        coverage=coverage,
        diversity=diversity,
        popularity=0.5,
        n_users=69,
    )


# Distinct values everywhere, so a swapped axis or a mixed-up series changes an outcome.
ROWS = [
    ("genre", 1.0, _m(0.12, 0.31, 0.050)),
    ("genre", 0.9, _m(0.11, 0.42, 0.071)),
    ("genre", 0.5, _m(0.08, 0.77, 0.123)),
    ("embedding", 1.0, _m(0.12, 0.31, 0.050)),
    ("embedding", 0.9, _m(0.10, 0.35, 0.064)),
    ("embedding", 0.5, _m(0.09, 0.40, 0.088)),
]


@pytest.fixture
def figure():
    return plot_tradeoff(ROWS, k=10)


def test_one_line_per_similarity_with_diversity_on_x_and_recall_on_y(figure):
    (axes,) = figure.axes
    lines = axes.get_lines()
    assert len(lines) == 2
    assert list(lines[0].get_xdata()) == [0.31, 0.42, 0.77]
    assert list(lines[0].get_ydata()) == [0.12, 0.11, 0.08]
    assert list(lines[1].get_xdata()) == [0.31, 0.35, 0.40]
    assert list(lines[1].get_ydata()) == [0.12, 0.10, 0.09]
    assert [line.get_marker() for line in lines] != ["None", "None"]


def test_every_marker_is_annotated_with_coverage_percentage_and_lambda(figure):
    (axes,) = figure.axes
    texts = [t.get_text() for t in axes.texts]
    assert texts == [
        "λ = 1.0, 5.0%",
        "λ = 0.9, 7.1%",
        "λ = 0.5, 12.3%",
        "λ = 1.0, 5.0%",
        "λ = 0.9, 6.4%",
        "λ = 0.5, 8.8%",
    ]
    # each annotation sits on its own marker
    points = [(t.xy[0], t.xy[1]) for t in axes.texts]
    assert points == [
        (0.31, 0.12),
        (0.42, 0.11),
        (0.77, 0.08),
        (0.31, 0.12),
        (0.35, 0.10),
        (0.40, 0.09),
    ]


def test_labels_title_and_legend(figure):
    (axes,) = figure.axes
    assert "diversity" in axes.get_xlabel().lower()
    assert axes.get_ylabel() == "Recall@10"
    assert "validation, k = 10" in axes.get_title()
    legend = axes.get_legend()
    assert [t.get_text() for t in legend.get_texts()] == ["genre", "embedding"]


def test_k_is_used_in_label_and_title():
    fig = plot_tradeoff(ROWS, k=5)
    (axes,) = fig.axes
    assert axes.get_ylabel() == "Recall@5"
    assert "k = 5" in axes.get_title()


def test_figure_uses_the_agg_canvas_and_is_not_registered_with_pyplot(figure):
    assert isinstance(figure.canvas, FigureCanvasAgg)
    import sys

    pyplot = sys.modules.get("matplotlib.pyplot")
    assert pyplot is None or pyplot.get_fignums() == []


def test_a_single_similarity_gives_one_line_and_a_legend():
    fig = plot_tradeoff(ROWS[:3], k=10)
    (axes,) = fig.axes
    assert len(axes.get_lines()) == 1
    assert [t.get_text() for t in axes.get_legend().get_texts()] == ["genre"]


def test_empty_rows_raise():
    with pytest.raises(ValueError):
        plot_tradeoff([], k=10)


def test_save_figure_writes_a_png_and_creates_the_folder(figure, tmp_path):
    target = tmp_path / "new" / "deeper" / "chart.png"
    save_figure(figure, target)
    data = target.read_bytes()
    assert data.startswith(PNG_SIGNATURE) and len(data) > 1000
    # IHDR width and height: 7 x 5 inches at 150 dpi
    width, height = struct.unpack(">II", data[16:24])
    assert (width, height) == (7 * 150, 5 * 150)


def test_save_figure_overwrites_an_existing_file(figure, tmp_path):
    target = tmp_path / "chart.png"
    target.write_bytes(b"old")
    save_figure(figure, target)
    assert target.read_bytes().startswith(PNG_SIGNATURE)

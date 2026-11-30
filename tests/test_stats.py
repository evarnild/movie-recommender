from types import SimpleNamespace

import pandas as pd
import pytest

from movie_recommender.stats import DataSummary, render_markdown, render_mf_markdown, summarize


def _dataset(rows, n_users, n_items):
    ratings = pd.DataFrame(rows, columns=["user_idx", "item_idx", "rating"])
    return SimpleNamespace(ratings=ratings, n_users=n_users, n_items=n_items)


# 4 users, 5 items, 8 ratings. Item 0 and item 1 tie at 3 ratings; item 4 has none.
# The share is the same whichever tied item is taken.
SMALL = _dataset(
    [(0, 0, 5), (1, 0, 4), (2, 0, 4), (0, 1, 3), (1, 1, 1), (3, 1, 5), (2, 2, 2), (3, 3, 4)],
    n_users=4,
    n_items=5,
)


def test_summarize_hand_computed_counts():
    s = summarize(SMALL)
    assert (s.n_users, s.n_items, s.n_ratings) == (4, 5, 8)
    assert s.sparsity == pytest.approx(0.6)
    assert s.rating_counts == {1: 1, 2: 1, 3: 1, 4: 3, 5: 2}
    assert s.unrated_items == 1


def test_top_decile_share_same_whichever_tied_item_is_taken():
    s = summarize(SMALL)
    assert s.top_decile_items == 1  # ceil(0.10 * 5)
    assert s.top_decile_share == pytest.approx(3 / 8)


def test_top_decile_size_is_ceil_not_floor():
    # 12 items -> ceil(1.2) = 2 items. Item 0 has 5 ratings, item 1 has 3, item 2 has 2.
    rows = [(u, 0, 5) for u in range(5)] + [(u, 1, 4) for u in range(3)]
    rows += [(u, 2, 3) for u in range(2)]
    s = summarize(_dataset(rows, n_users=5, n_items=12))
    assert s.top_decile_items == 2
    assert s.top_decile_share == pytest.approx(8 / 10)
    assert s.unrated_items == 9


def test_top_decile_size_exact_multiple_of_ten():
    # 50 items -> exactly 5 items (integer ceil, exact for any n).
    rows = [(0, i, 3) for i in range(50)]
    s = summarize(_dataset(rows, n_users=1, n_items=50))
    assert s.top_decile_items == 5
    assert s.top_decile_share == pytest.approx(5 / 50)


def test_top_decile_share_with_tie_at_the_boundary():
    # Items 1 and 2 tie below item 0; with 20 items the decile is 2 items, so
    # item 0 plus one of the tied items is taken; the share is the same either way.
    rows = [(0, 0, 5), (1, 0, 5), (2, 0, 5), (0, 1, 4), (0, 2, 4)]
    s = summarize(_dataset(rows, n_users=3, n_items=20))
    assert s.top_decile_items == 2
    assert s.top_decile_share == pytest.approx(4 / 5)


def test_rating_value_never_given_counts_zero():
    s = summarize(_dataset([(0, 0, 1), (1, 0, 3), (2, 1, 5)], n_users=3, n_items=2))
    assert s.rating_counts == {1: 1, 2: 0, 3: 1, 4: 0, 5: 1}


def test_summarize_empty_ratings_raises():
    with pytest.raises(ValueError, match="no ratings"):
        summarize(_dataset([], n_users=0, n_items=3))


def test_render_markdown_exact():
    summary = DataSummary(
        n_users=943,
        n_items=1682,
        n_ratings=100_000,
        sparsity=0.93696,
        rating_counts={1: 6110, 2: 11370, 3: 27145, 4: 34174, 5: 21201},
        top_decile_items=169,
        top_decile_share=0.4567,
        unrated_items=0,
    )
    assert render_markdown(summary) == (
        "| Measure | Value |\n"
        "| --- | ---: |\n"
        "| Users | 943 |\n"
        "| Items | 1,682 |\n"
        "| Ratings | 100,000 |\n"
        "| Sparsity | 93.70% |\n"
        "| Items with no rating | 0 |\n"
        "| Share of ratings on the top 10% of items (169 items) | 45.7% |\n"
        "\n"
        "| Rating | Count | Share |\n"
        "| ---: | ---: | ---: |\n"
        "| 1 | 6,110 | 6.1% |\n"
        "| 2 | 11,370 | 11.4% |\n"
        "| 3 | 27,145 | 27.1% |\n"
        "| 4 | 34,174 | 34.2% |\n"
        "| 5 | 21,201 | 21.2% |\n"
    )


def test_decile_share_agrees_with_top_decile_items():
    from movie_recommender.metrics import top_decile_items

    # 12 items with distinct counts (item i has i + 1 ratings), so no tie hides a mismatch.
    rows = [(u, item, 3) for item in range(12) for u in range(item + 1)]
    dataset = _dataset(rows, n_users=12, n_items=12)
    head = top_decile_items(dataset.ratings, 12)
    held = dataset.ratings["item_idx"].isin(head).sum() / len(dataset.ratings)
    assert len(head) == 2
    assert summarize(dataset).top_decile_share == pytest.approx(held)


def test_render_mf_markdown_exact_block():
    result = SimpleNamespace(
        train_loss=[1.25, 0.9, 0.8],
        val_rmse=[1.1, 0.95, 0.97],
        best_epoch=2,
        baseline_rmse=1.2,
        n_val_rows=1500,
        n_train_rows=80000,
        stopped_early=True,
    )
    assert render_mf_markdown(result) == (
        "| Measure | Value |\n"
        "| --- | ---: |\n"
        "| Training rows | 80,000 |\n"
        "| Validation rows used (user and item seen in train) | 1,500 |\n"
        "| Epochs run | 3 |\n"
        "| Best epoch | 2 |\n"
        "| Training loss, first epoch (MSE) | 1.2500 |\n"
        "| Training loss, last epoch (MSE) | 0.8000 |\n"
        "| Validation RMSE, best epoch | 0.9500 |\n"
        "| Validation RMSE, global-mean baseline (same rows) | 1.2000 |\n"
        "| Improvement over the baseline | 20.8% |\n"
    )

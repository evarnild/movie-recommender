"""Summary statistics of the ratings and their Markdown rendering (pure core).

Takes any object shaped like `data.Dataset` (see `_Rated`) so this module
never imports `data`, which sits in the I/O layer.
"""

from dataclasses import dataclass
from typing import Protocol

import numpy as np
from pandas import DataFrame

RATING_VALUES = (1, 2, 3, 4, 5)


class _Rated(Protocol):
    """What `summarize` needs from a dataset: `ratings` with `item_idx` and `rating`."""

    @property
    def ratings(self) -> DataFrame: ...

    @property
    def n_users(self) -> int: ...

    @property
    def n_items(self) -> int: ...


@dataclass(frozen=True)
class DataSummary:
    n_users: int
    n_items: int
    n_ratings: int
    sparsity: float
    rating_counts: dict[int, int]
    top_decile_items: int
    top_decile_share: float
    unrated_items: int


def summarize(dataset: _Rated) -> DataSummary:
    n_users, n_items = dataset.n_users, dataset.n_items
    ratings = dataset.ratings
    n_ratings = len(ratings)
    if n_ratings == 0:
        raise ValueError("dataset has no ratings")

    # I2: sparsity is the share of empty cells of the users x items matrix.
    sparsity = 1 - n_ratings / (n_users * n_items)

    per_item = np.bincount(ratings["item_idx"].to_numpy(), minlength=n_items)
    # I1: the top 10% is of the whole catalogue (every item, rated or not),
    # ranked by rating count; a stable sort breaks ties by lower item_idx.
    # Integer ceil: exact for any n.
    top_n = -(-n_items // 10)
    top_items = np.argsort(-per_item, kind="stable")[:top_n]
    top_share = float(per_item[top_items].sum()) / n_ratings

    counts = ratings["rating"].value_counts()
    return DataSummary(
        n_users=n_users,
        n_items=n_items,
        n_ratings=n_ratings,
        sparsity=sparsity,
        rating_counts={r: int(counts.get(r, 0)) for r in RATING_VALUES},
        top_decile_items=top_n,
        top_decile_share=top_share,
        unrated_items=int((per_item == 0).sum()),
    )


def render_markdown(summary: DataSummary) -> str:
    lines = [
        "| Measure | Value |",
        "| --- | ---: |",
        f"| Users | {summary.n_users:,} |",
        f"| Items | {summary.n_items:,} |",
        f"| Ratings | {summary.n_ratings:,} |",
        f"| Sparsity | {summary.sparsity * 100:.2f}% |",
        f"| Items with no rating | {summary.unrated_items:,} |",
        f"| Share of ratings on the top 10% of items ({summary.top_decile_items:,} items) "
        f"| {summary.top_decile_share * 100:.1f}% |",
        "",
        "| Rating | Count | Share |",
        "| ---: | ---: | ---: |",
    ]
    for rating, count in summary.rating_counts.items():
        lines.append(f"| {rating} | {count:,} | {count / summary.n_ratings * 100:.1f}% |")
    return "\n".join(lines) + "\n"


class _MfResult(Protocol):
    """What `render_mf_markdown` needs from `train.TrainResult` (stats never imports `train`)."""

    @property
    def train_loss(self) -> list[float]: ...

    @property
    def val_rmse(self) -> list[float]: ...

    @property
    def best_epoch(self) -> int: ...

    @property
    def baseline_rmse(self) -> float: ...

    @property
    def n_val_rows(self) -> int: ...

    @property
    def n_train_rows(self) -> int: ...


def render_mf_markdown(result: _MfResult) -> str:
    # B10 reads (result, config); no config value appears in the block, so only the result.
    """The matrix-factorisation block: one measure per row, losses and RMSE to 4 decimals."""
    best = result.val_rmse[result.best_epoch - 1]
    gain = (result.baseline_rmse - best) / result.baseline_rmse * 100
    lines = [
        "| Measure | Value |",
        "| --- | ---: |",
        f"| Training rows | {result.n_train_rows:,} |",
        f"| Validation rows used (user and item seen in train) | {result.n_val_rows:,} |",
        f"| Epochs run | {len(result.val_rmse)} |",
        f"| Best epoch | {result.best_epoch} |",
        f"| Training loss, first epoch (MSE) | {result.train_loss[0]:.4f} |",
        f"| Training loss, last epoch (MSE) | {result.train_loss[-1]:.4f} |",
        f"| Validation RMSE, best epoch | {best:.4f} |",
        f"| Validation RMSE, global-mean baseline (same rows) | {result.baseline_rmse:.4f} |",
        f"| Improvement over the baseline | {gain:.1f}% |",
    ]
    return "\n".join(lines) + "\n"

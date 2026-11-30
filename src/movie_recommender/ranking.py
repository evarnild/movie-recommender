"""Ranking from scores: masking, top-k, BPR training pairs and negatives (pure core).

Arrays and dataframes in, arrays and lists out. Works on frames with the
`Dataset.ratings` columns (`user_idx`, `item_idx`, `rating`).
"""

import numpy as np
from pandas import DataFrame

from movie_recommender.split import RELEVANT_MIN_RATING


def warm_rows(val: DataFrame, train: DataFrame) -> DataFrame:
    """The rows of `val` whose user and item both appear in `train` (the cold rule).

    The one place this rule lives for training: a model cannot be judged on a
    user or item it never saw.
    """
    keep = val["user_idx"].isin(train["user_idx"]) & val["item_idx"].isin(train["item_idx"])
    return val[keep]


def seen_matrix(train: DataFrame, n_users: int, n_items: int) -> np.ndarray:
    """Boolean (n_users, n_items), True where `train` has a row, whatever the rating."""
    seen = np.zeros((n_users, n_items), dtype=bool)
    users = train["user_idx"].to_numpy(dtype=np.int64)
    items = train["item_idx"].to_numpy(dtype=np.int64)
    seen[users, items] = True
    return seen


def warm_items(train: DataFrame, n_items: int) -> np.ndarray:
    """Boolean (n_items,), True for items with at least one row in `train`.

    I1: ranking candidates for every recommender. A cold item's embedding is
    untrained, so its score is arbitrary, and it cannot be a hit because the
    evaluation set drops cold items.
    """
    warm = np.zeros(n_items, dtype=bool)
    warm[train["item_idx"].to_numpy(dtype=np.int64)] = True
    return warm


def top_k_masked(
    scores: np.ndarray, seen: np.ndarray, candidate: np.ndarray, k: int
) -> list[list[int]]:
    """Per row, the `k` best eligible item indices, best first, ties by the lower index.

    An item is eligible when `candidate[item]` is true and `seen[row, item]` is
    false. A row with fewer than `k` eligible items is returned shorter.
    """
    if scores.shape != seen.shape or candidate.shape != (scores.shape[1],):
        raise ValueError("scores, seen and candidate shapes do not agree")
    eligible = candidate[None, :] & ~seen
    rows: list[list[int]] = []
    for row in range(scores.shape[0]):
        items = np.flatnonzero(eligible[row])
        order = np.argsort(-scores[row, items], kind="stable")  # stable: lower index first
        rows.append([int(item) for item in items[order][:k]])
    return rows


def recommend_by_scores(
    scores: np.ndarray, users: np.ndarray, train: DataFrame, n_users: int, n_items: int, k: int
) -> dict[int, list[int]]:
    """A recommendation set from scores: row i of `scores` is user `users[i]`.

    Candidates are the warm items; each user's train items are masked (any rating).
    """
    if k < 1:
        raise ValueError("k must be at least 1")
    if scores.shape != (len(users), n_items):
        raise ValueError(f"scores must be ({len(users)}, {n_items}), got {scores.shape}")
    seen = seen_matrix(train, n_users, n_items)[np.asarray(users, dtype=np.int64)]
    lists = top_k_masked(scores, seen, warm_items(train, n_items), k)
    return {int(user): items for user, items in zip(users, lists, strict=True)}


def positive_pairs(train: DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """(user_idx, item_idx) of the train rows rated `RELEVANT_MIN_RATING` or more, in row order."""
    positive = train[train["rating"] >= RELEVANT_MIN_RATING]
    return (
        positive["user_idx"].to_numpy(dtype=np.int64),
        positive["item_idx"].to_numpy(dtype=np.int64),
    )


def sample_negatives(users: np.ndarray, rated: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """One item per entry of `users`, uniform over the items that user has not rated.

    `rated` is `seen_matrix`: any train rating counts, including one below 4.
    Rejection: entries that hit a rated item are redrawn until none does.
    """
    users = np.asarray(users, dtype=np.int64)
    n_items = rated.shape[1]
    if len(users) == 0:
        return np.empty(0, dtype=np.int64)
    if rated[users].all(axis=1).any():
        raise ValueError("a user has rated every item: no negative to draw")
    drawn = rng.integers(0, n_items, size=len(users))
    bad = rated[users, drawn]
    while bad.any():
        drawn[bad] = rng.integers(0, n_items, size=int(bad.sum()))
        bad = rated[users, drawn]
    return drawn.astype(np.int64)

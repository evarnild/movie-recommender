"""The popularity baseline: the most rated train items a user has not seen (pure core)."""

import numpy as np
from pandas import DataFrame


def popularity_ranking(train: DataFrame, n_items: int) -> np.ndarray:
    """All `n_items` item indices, most train ratings first.

    The single place that sorts by popularity: a stable sort breaks ties by the
    lower item_idx, and items with no rating come last in index order.
    """
    per_item = np.bincount(train["item_idx"].to_numpy(dtype=np.int64), minlength=n_items)
    return np.argsort(-per_item, kind="stable")


def recommend_popular(
    train: DataFrame, users: np.ndarray, k: int, n_items: int
) -> dict[int, list[int]]:
    """For each user, the first `k` popular items with no row for that user in `train`.

    I6: seen items are those rated in train only; a user's validation ratings are
    the answers and are not masked. A user absent from train has seen nothing.
    """
    if k < 1:
        raise ValueError("k must be at least 1")
    ranking = popularity_ranking(train, n_items).tolist()
    seen_by_user = {
        int(user): set(items.tolist()) for user, items in train.groupby("user_idx")["item_idx"]
    }
    recommendations: dict[int, list[int]] = {}
    for user in users:
        seen = seen_by_user.get(int(user), set())
        recommendations[int(user)] = [item for item in ranking if item not in seen][:k]
    return recommendations

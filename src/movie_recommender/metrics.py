"""Ranking metrics, the evaluation of a recommendation set and its Markdown (pure core).

A recommendation list is a sequence of distinct `item_idx`, best first; only the
first `k` entries count and a shorter list is scored as it is (no padding).
"""

from collections.abc import Collection, Sequence
from itertools import combinations
from math import log2

import numpy as np


def recall_at_k(recommended: Sequence[int], relevant: Collection[int], k: int) -> float:
    # I1: divide by |relevant|, the usual definition; the "R-recall" alternative
    # (min(k, |relevant|)) would cap scores differently when users have many positives.
    if len(relevant) == 0:
        raise ValueError("relevant must not be empty")
    relevant_set = set(relevant)
    hits = sum(1 for item in recommended[:k] if item in relevant_set)
    return hits / len(relevant_set)


def ndcg_at_k(recommended: Sequence[int], relevant: Collection[int], k: int) -> float:
    # I2: binary gains, discount 1 / log2(rank + 1) with a 1-based rank (index + 2
    # below); the ideal list holds min(k, |relevant|) hits.
    if len(relevant) == 0:
        raise ValueError("relevant must not be empty")
    relevant_set = set(relevant)
    dcg = sum(
        1 / log2(index + 2) for index, item in enumerate(recommended[:k]) if item in relevant_set
    )
    ideal = sum(1 / log2(rank + 1) for rank in range(1, min(k, len(relevant_set)) + 1))
    return dcg / ideal


def intra_list_diversity(recommended: Sequence[int], genres: np.ndarray, k: int) -> float:
    # I5: mean Jaccard distance over unordered pairs of the first k items; two items
    # with no genre at all count as identical (distance 0); under two items scores 0.0.
    top = [int(item) for item in recommended[:k]]
    if len(top) < 2:
        return 0.0
    flags = genres[top] != 0
    total = 0.0
    for a, b in combinations(range(len(top)), 2):
        union = int(np.count_nonzero(flags[a] | flags[b]))
        if union:
            total += 1 - int(np.count_nonzero(flags[a] & flags[b])) / union
    return total / (len(top) * (len(top) - 1) // 2)


def popularity_share(recommended: Sequence[int], popular: Collection[int], k: int) -> float:
    top = recommended[:k]
    if len(top) == 0:
        return 0.0
    return sum(1 for item in top if item in popular) / len(top)

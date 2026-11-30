"""Greedy MMR re-ranking: relevance, similarity matrices and the pick loop (pure core).

Arrays and lists in, the same out. Candidate lists come from the caller, so this
module never sees a model or a dataset.
"""

from collections.abc import Callable, Mapping, Sequence

import numpy as np


def normalise_scores(scores: Sequence[float] | np.ndarray) -> np.ndarray:
    """Min-max scale one user's candidate scores to [0, 1]; all equal gives all 1.0."""
    values = np.asarray(scores, dtype=np.float64)
    if values.ndim != 1 or len(values) == 0:
        raise ValueError("scores must be a non-empty 1-D sequence")
    low, high = values.min(), values.max()
    if high == low:
        return np.ones(len(values))
    return (values - low) / (high - low)


def jaccard_similarity(genres: np.ndarray, items: Sequence[int]) -> np.ndarray:
    """(m, m) genre Jaccard similarity of the listed items, in the order given.

    A pair with an empty union has similarity 1.0, so 1 minus the matrix is the
    pairwise distance `metrics.intra_list_diversity` averages.
    """
    flags = (genres[[int(i) for i in items]] != 0).astype(np.int64)
    inter = flags @ flags.T
    sizes = flags.sum(axis=1)
    union = sizes[:, None] + sizes[None, :] - inter
    sim = np.ones(inter.shape)
    np.divide(inter, union, out=sim, where=union > 0)
    return sim


def cosine_similarity(vectors: np.ndarray, items: Sequence[int]) -> np.ndarray:
    """(m, m) cosine similarity of the listed items' vectors, in the order given.

    A zero vector has similarity 0 with every other item and 1.0 with itself.
    """
    rows = np.asarray(vectors, dtype=np.float64)[[int(i) for i in items]]
    norms = np.linalg.norm(rows, axis=1)
    unit = np.zeros_like(rows)
    nonzero = norms > 0
    unit[nonzero] = rows[nonzero] / norms[nonzero, None]
    sim = unit @ unit.T
    np.fill_diagonal(sim, 1.0)
    return sim


def mmr_rerank(
    candidates: Sequence[int],
    scores: Sequence[float] | np.ndarray,
    similarity: np.ndarray,
    k: int,
    lam: float,
) -> list[int]:
    """Greedy maximal marginal relevance over one user's candidates.

    Each round picks the unpicked candidate with the highest
    `lam * relevance - (1 - lam) * max similarity to the picked items`
    (relevance is the min-max of `scores`; the penalty is 0 for the first pick).
    A tie goes to the earlier position in `candidates`. Returns `min(k, m)` items.
    """
    m = len(candidates)
    if not 0.0 <= lam <= 1.0:
        raise ValueError(f"lam must be in [0, 1], got {lam}")
    if k < 1:
        raise ValueError("k must be at least 1")
    if m == 0:
        raise ValueError("candidates must not be empty")
    if len(scores) != m:
        raise ValueError(f"{len(scores)} scores for {m} candidates")
    if np.shape(similarity) != (m, m):
        raise ValueError(f"similarity must be ({m}, {m}), got {np.shape(similarity)}")
    relevance = normalise_scores(scores)
    sim = np.asarray(similarity, dtype=np.float64)
    picked: list[int] = []  # positions in `candidates`
    free = np.ones(m, dtype=bool)
    # Max similarity to the picked items so far. Nothing is picked in round one, so it
    # is 0 there; after that it is a running max (not a mean or a sum). At lam == 1 the
    # penalty is left out of the objective, so no similarity value can change the result.
    penalty = np.zeros(m)
    for _ in range(min(k, m)):
        objective = lam * relevance
        if lam < 1.0:
            objective = objective - (1.0 - lam) * penalty
        objective = np.where(free, objective, -np.inf)
        best = int(np.argmax(objective))  # the first maximum: the earlier position wins a tie
        penalty = sim[:, best].copy() if not picked else np.maximum(penalty, sim[:, best])
        picked.append(best)
        free[best] = False
    return [int(candidates[i]) for i in picked]


def rerank_users(
    recommendation_scores: Mapping[int, tuple[Sequence[int], Sequence[float]]],
    similarity_of: Callable[[Sequence[int]], np.ndarray],
    k: int,
    lam: float,
) -> dict[int, list[int]]:
    """`mmr_rerank` for every user of `user_idx -> (candidates, scores)`.

    `similarity_of(candidates)` returns that list's (m, m) similarity matrix.
    """
    return {
        int(user): mmr_rerank(candidates, scores, similarity_of(candidates), k, lam)
        for user, (candidates, scores) in recommendation_scores.items()
    }

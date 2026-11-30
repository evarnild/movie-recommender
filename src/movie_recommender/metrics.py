"""Ranking metrics, the evaluation of a recommendation set and its Markdown (pure core).

A recommendation list is a sequence of distinct `item_idx`, best first; only the
first `k` entries count and a shorter list is scored as it is (no padding).
"""

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations
from math import log2

import numpy as np
from pandas import DataFrame

from movie_recommender.baseline import popularity_ranking
from movie_recommender.split import EvalSet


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


def mrr_at_k(recommended: Sequence[int], relevant: Collection[int], k: int) -> float:
    # I1: the "list" is the first k entries, so a first hit beyond rank k scores 0.
    # I2: a list with no relevant item in the first k scores 0.0 (ZDF's page is silent).
    if len(relevant) == 0:
        raise ValueError("relevant must not be empty")
    if k < 1:
        raise ValueError("k must be at least 1")
    relevant_set = set(relevant)
    for index, item in enumerate(recommended[:k]):
        if item in relevant_set:
            return 1 / (index + 1)
    return 0.0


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
    # A short list is divided by its own length, not by k (no padding, per the spec);
    # nothing changes when every list has k items.
    if len(top) == 0:
        return 0.0
    return sum(1 for item in top if item in popular) / len(top)


@dataclass(frozen=True)
class Metrics:
    recall: float
    ndcg: float
    mrr: float
    coverage: float
    diversity: float
    popularity: float
    n_users: int


def relevant_by_user(relevant: DataFrame) -> dict[int, set[int]]:
    """`EvalSet.relevant` as user_idx -> set of relevant item_idx (plain ints)."""
    return {
        int(user): {int(item) for item in items}
        for user, items in relevant.groupby("user_idx")["item_idx"]
    }


def top_decile_items(train: DataFrame, n_items: int) -> set[int]:
    """The `ceil(0.10 * n_items)` items with most train rows (the head of the catalogue).

    I4: "10% most popular" is of the whole catalogue by train count, as in the
    data summary; the order and tie rule come from `popularity_ranking` so the
    two can never disagree. Integer ceil: exact for any n.
    """
    top_n = -(-n_items // 10)
    return {int(item) for item in popularity_ranking(train, n_items)[:top_n]}


def evaluate(
    recommendations: Mapping[int, Sequence[int]],
    relevant_by_user: Mapping[int, Collection[int]],
    genres: np.ndarray,
    popular: Collection[int],
    n_items: int,
    k: int,
) -> Metrics:
    """Mean per-user metrics over the users of `recommendations`, plus catalogue coverage.

    I3: coverage is the distinct items in the union of those users' top-k lists
    over `n_items`, the whole catalogue (not only the items present in train).
    I3: mrr is the mean over users of one reciprocal rank per top-k list (one list per user).
    """
    if len(recommendations) == 0:
        raise ValueError("the recommendation set is empty")
    missing = [user for user in recommendations if user not in relevant_by_user]
    if missing:
        raise ValueError(f"no relevant items for users {missing[:3]}")
    users = list(recommendations)
    shown: set[int] = set()
    for user in users:
        shown.update(int(item) for item in recommendations[user][:k])

    def mean(score) -> float:
        return float(np.mean([score(user, recommendations[user]) for user in users]))

    return Metrics(
        recall=mean(lambda u, rec: recall_at_k(rec, relevant_by_user[u], k)),
        ndcg=mean(lambda u, rec: ndcg_at_k(rec, relevant_by_user[u], k)),
        mrr=mean(lambda u, rec: mrr_at_k(rec, relevant_by_user[u], k)),
        coverage=len(shown) / n_items,
        diversity=mean(lambda u, rec: intra_list_diversity(rec, genres, k)),
        popularity=mean(lambda u, rec: popularity_share(rec, popular, k)),
        n_users=len(users),
    )


def render_results_markdown(metrics: Metrics, k: int, eval_set: EvalSet) -> str:
    """The results table: one row, the popularity baseline, fractions with 4 decimals."""
    lines = [
        f"| Model | Recall@{k} | NDCG@{k} | MRR@{k} | Coverage | Diversity | Popularity "
        "| Users evaluated | Users dropped (not in train) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        f"| popularity | {metrics.recall:.4f} | {metrics.ndcg:.4f} | {metrics.mrr:.4f} "
        f"| {metrics.coverage:.4f} "
        f"| {metrics.diversity:.4f} | {metrics.popularity:.4f} "
        f"| {metrics.n_users:,} | {eval_set.n_users_cold:,} |",
    ]
    return "\n".join(lines) + "\n"


def render_ranking_markdown(rows: Mapping[str, Metrics], k: int, eval_set: EvalSet) -> str:
    """The ranking comparison: one row per recommender, in the order of `rows`.

    Fractions with 4 decimals as in `render_results_markdown`; the users dropped for being
    absent from train (the same for every row) are stated once under the table.
    """
    lines = [
        f"| Model | Recall@{k} | NDCG@{k} | MRR@{k} | Coverage | Diversity | Popularity "
        "| Users evaluated |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, m in rows.items():
        lines.append(
            f"| {name} | {m.recall:.4f} | {m.ndcg:.4f} | {m.mrr:.4f} | {m.coverage:.4f} "
            f"| {m.diversity:.4f} | {m.popularity:.4f} | {m.n_users:,} |"
        )
    lines += ["", f"Users dropped (not in train): {eval_set.n_users_cold:,}"]
    return "\n".join(lines) + "\n"


def render_mmr_markdown(
    rows: Sequence[tuple[str, float, Metrics]], k: int, eval_set: EvalSet
) -> str:
    """The MMR sweep: one table per similarity (in order of first appearance).

    `rows` are `(similarity name, lambda, Metrics)`; each similarity needs a lambda = 1.0
    row, the plain list its recall change is measured from, in percentage points with
    one decimal and a sign. The header says "lambda" in ASCII so the block prints on
    consoles that cannot encode the Greek letter.
    """
    if not rows:
        raise ValueError("no rows")
    groups: dict[str, list[tuple[float, Metrics]]] = {}
    for name, lam, m in rows:
        groups.setdefault(name, []).append((lam, m))
    lines: list[str] = []
    for name, group in groups.items():
        base = [m.recall for lam, m in group if lam == 1.0]
        if not base:
            raise ValueError(f"similarity {name!r} has no lambda = 1.0 row")
        lines += [
            f"Similarity: {name}",
            "",
            f"| lambda | Recall@{k} | NDCG@{k} | MRR@{k} | Coverage | Diversity | Popularity "
            "| Recall change vs lambda = 1.0 (points) |",
            "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for lam, m in group:
            change = f"{100 * (m.recall - base[0]):+.1f}"
            change = "+0.0" if change == "-0.0" else change
            lines.append(
                f"| {lam:.1f} | {m.recall:.4f} | {m.ndcg:.4f} | {m.mrr:.4f} | {m.coverage:.4f} "
                f"| {m.diversity:.4f} | {m.popularity:.4f} | {change} |"
            )
        lines.append("")
    lines += [
        f"Users evaluated: {rows[0][2].n_users:,}",
        f"Users dropped (not in train): {eval_set.n_users_cold:,}",
    ]
    return "\n".join(lines) + "\n"

"""Time-based train/validation/test split and ranking evaluation sets (pure core).

Works on dataframes shaped like `data.Dataset.ratings` (`user_idx`, `item_idx`,
`rating`, `timestamp`); it never imports `data` and never touches files.
"""

from dataclasses import dataclass
from fractions import Fraction
from math import ceil

import numpy as np
import pandas as pd
from pandas import DataFrame


@dataclass(frozen=True)
class Split:
    train: DataFrame
    val: DataFrame
    test: DataFrame


def _cut_position(frac: Fraction, n: int) -> int:
    # Exact rational arithmetic: float `(0.1 + 0.2) * 10` is 3.0000000000000004
    # and would ceil to 4 instead of 3.
    return ceil(frac * n) - 1


def time_split(ratings: DataFrame, train_frac: float = 0.8, val_frac: float = 0.1) -> Split:
    """Split by timestamp value into train, val and test; indices stay global.

    I1: "oldest 80% / next 10% / newest 10%" is read as cuts at timestamp
    *values* (the sorted timestamp at position ceil(frac * n) - 1), with all
    ratings of one timestamp in one period. The brief's checkpoint is "<=";
    the stricter "<" makes the result independent of the order of tied rows.
    Train, and train plus validation, hold at least their requested share
    (a tie moves a cut later); validation and test can be smaller than
    requested (real data: validation 9,997 of 10,000).
    """
    if not (0 < train_frac < 1 and 0 < val_frac < 1):
        raise ValueError(f"fractions must be in (0, 1), got {train_frac} and {val_frac}")
    # str() keeps the decimal the caller wrote (0.1, not 0.1000000000000000055...).
    train_q, val_q = Fraction(str(train_frac)), Fraction(str(val_frac))
    if train_q + val_q >= 1:
        raise ValueError(f"train_frac + val_frac must be below 1, got {train_frac} + {val_frac}")
    n = len(ratings)
    if n == 0:
        raise ValueError("no ratings to split")

    ordered = np.sort(ratings["timestamp"].to_numpy())
    t_train = ordered[_cut_position(train_q, n)]
    t_val = ordered[_cut_position(train_q + val_q, n)]
    stamp = ratings["timestamp"]
    split = Split(
        train=ratings[stamp <= t_train],
        val=ratings[(stamp > t_train) & (stamp <= t_val)],
        test=ratings[stamp > t_val],
    )
    for name, period in (("train", split.train), ("val", split.val), ("test", split.test)):
        if len(period) == 0:
            raise ValueError(f"the {name} period is empty (too many equal timestamps?)")
    return split


RELEVANT_MIN_RATING = 4


@dataclass(frozen=True)
class EvalSet:
    relevant: DataFrame  # columns user_idx, item_idx; sorted, no duplicates
    users: np.ndarray  # sorted user_idx with at least one relevant row
    n_ratings: int
    n_users_in_period: int
    n_items_in_period: int
    n_users_cold: int
    n_items_cold: int
    n_ratings_cold: int
    n_relevant_raw: int
    n_relevant_dropped: int
    n_users_without_relevant: int


def evaluation_set(period: DataFrame, train: DataFrame) -> EvalSet:
    """Relevant (user, item) pairs of `period` that a model trained on `train` can score.

    I2: relevance is judged per period (rating >= RELEVANT_MIN_RATING); a pair
    already in train is still relevant here, masking is a later step.
    I3: rows whose user or item is absent from train are dropped from
    `relevant` (and so from `users`): a model cannot score what it never saw.
    I4: the cold counts are over all ratings in the period, not only relevant
    ones, so they describe the data (they matter for cold start, step 7).
    """
    user_cold = ~period["user_idx"].isin(train["user_idx"])
    item_cold = ~period["item_idx"].isin(train["item_idx"])
    cold = user_cold | item_cold
    liked = period["rating"] >= RELEVANT_MIN_RATING

    relevant = (
        period.loc[liked & ~cold, ["user_idx", "item_idx"]]
        .drop_duplicates()
        .sort_values(["user_idx", "item_idx"])
        .reset_index(drop=True)
    )
    users = np.sort(relevant["user_idx"].unique())
    warm_users = period.loc[~user_cold, "user_idx"].unique()
    return EvalSet(
        relevant=relevant,
        users=users,
        n_ratings=len(period),
        n_users_in_period=int(period["user_idx"].nunique()),
        n_items_in_period=int(period["item_idx"].nunique()),
        n_users_cold=int(period.loc[user_cold, "user_idx"].nunique()),
        n_items_cold=int(period.loc[item_cold, "item_idx"].nunique()),
        n_ratings_cold=int(cold.sum()),
        n_relevant_raw=int(liked.sum()),
        n_relevant_dropped=int((liked & cold).sum()),
        n_users_without_relevant=int(len(np.setdiff1d(warm_users, users))),
    )


def _day(timestamp: int) -> str:
    return pd.to_datetime(int(timestamp), unit="s", utc=True).strftime("%Y-%m-%d")


def _eval_table(title: str, ev: EvalSet) -> list[str]:
    return [
        f"{title}, against train:",
        "",
        "| Measure | Value |",
        "| --- | ---: |",
        f"| Ratings | {ev.n_ratings:,} |",
        f"| Users | {ev.n_users_in_period:,} |",
        f"| Users not in train | {ev.n_users_cold:,} |",
        f"| Items | {ev.n_items_in_period:,} |",
        f"| Items not in train | {ev.n_items_cold:,} |",
        f"| Ratings by a user or on an item not in train | {ev.n_ratings_cold:,} |",
        f"| Ratings of {RELEVANT_MIN_RATING} or more | {ev.n_relevant_raw:,} |",
        f"| of which dropped (user or item not in train) | {ev.n_relevant_dropped:,} |",
        f"| Users in train with no relevant rating left | {ev.n_users_without_relevant:,} |",
        f"| Users scored | {len(ev.users):,} |",
    ]


def render_split_markdown(split: Split, val_eval: EvalSet, test_eval: EvalSet) -> str:
    periods = (("Train", split.train), ("Validation", split.val), ("Test", split.test))
    total = sum(len(p) for _, p in periods)
    lines = [
        "| Period | Ratings | Share | First day (UTC) | Last day (UTC) |",
        "| --- | ---: | ---: | --- | --- |",
    ]
    for name, p in periods:
        first, last = _day(p["timestamp"].min()), _day(p["timestamp"].max())
        lines.append(f"| {name} | {len(p):,} | {len(p) / total * 100:.1f}% | {first} | {last} |")
    lines += ["", *_eval_table("Validation", val_eval), "", *_eval_table("Test", test_eval)]
    return "\n".join(lines) + "\n"

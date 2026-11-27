"""Time-based train/validation/test split and ranking evaluation sets (pure core).

Works on dataframes shaped like `data.Dataset.ratings` (`user_idx`, `item_idx`,
`rating`, `timestamp`); it never imports `data` and never touches files.
"""

from dataclasses import dataclass
from fractions import Fraction
from math import ceil

import numpy as np
from pandas import DataFrame


@dataclass(frozen=True)
class Split:
    train: DataFrame
    val: DataFrame
    test: DataFrame


def _cut_position(frac: Fraction, n: int) -> int:
    # Exact rational arithmetic: float `0.7 * 10` is 7.000000000000001 and
    # would ceil to 8.
    return ceil(frac * n) - 1


def time_split(ratings: DataFrame, train_frac: float = 0.8, val_frac: float = 0.1) -> Split:
    """Split by timestamp value into train, val and test; indices stay global.

    I1: "oldest 80% / next 10% / newest 10%" is read as cuts at timestamp
    *values* (the sorted timestamp at position ceil(frac * n) - 1), with all
    ratings of one timestamp in one period. The brief's checkpoint is "<=";
    the stricter "<" makes the result independent of the order of tied rows.
    Periods can therefore be slightly larger than requested, never smaller.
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

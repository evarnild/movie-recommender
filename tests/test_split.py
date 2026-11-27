import numpy as np
import pandas as pd
import pytest

from movie_recommender.split import time_split


def make(timestamps):
    n = len(timestamps)
    return pd.DataFrame(
        {
            "user_idx": np.arange(n) % 7 + 100,
            "item_idx": np.arange(n) * 3 + 5,
            "rating": np.arange(n) % 5 + 1,
            "timestamp": timestamps,
        }
    )


def test_checkpoint_sizes_order_and_partition():
    # Shuffled timestamps: row order is not time order.
    ts = [(i * 7) % 20 + 1000 for i in range(20)]
    ratings = make(ts)
    s = time_split(ratings)
    assert (len(s.train), len(s.val), len(s.test)) == (16, 2, 2)
    assert s.train["timestamp"].max() < s.val["timestamp"].min()
    assert s.val["timestamp"].max() < s.test["timestamp"].min()
    ids = [set(p["item_idx"]) for p in (s.train, s.val, s.test)]
    assert not (ids[0] & ids[1]) and not (ids[0] & ids[2]) and not (ids[1] & ids[2])
    assert ids[0] | ids[1] | ids[2] == set(ratings["item_idx"])
    for p in (s.train, s.val, s.test):
        assert p.index.is_monotonic_increasing  # input row order kept
        assert list(p.columns) == list(ratings.columns)


def test_ties_stay_together_and_cut_moves_later():
    ts = [10, 11, 12, 13, 14, 15, 17, 17, 17, 20]
    with pytest.raises(ValueError, match="empty"):  # val would be empty: both cuts hit 17
        time_split(make(ts))
    s = time_split(make([10, 11, 12, 13, 14, 15, 16, 17, 17, 20, 21, 22]))
    # n=12: train pos 9 -> 20; val pos 10 -> 21; ties at 17 are inside train
    assert s.train["timestamp"].tolist() == [10, 11, 12, 13, 14, 15, 16, 17, 17, 20]
    assert s.val["timestamp"].tolist() == [21]
    assert s.test["timestamp"].tolist() == [22]


def test_ties_at_both_cuts():
    ts = [1, 2, 3, 4, 5, 6, 7, 8, 8, 9, 9, 9, 10, 11, 12, 13, 13, 14, 15, 16]
    # n=20: train pos 15 -> 13, val pos 17 -> 14
    s = time_split(make(ts))
    assert s.train["timestamp"].max() == 13
    assert (s.train["timestamp"] == 13).sum() == 2
    assert s.val["timestamp"].tolist() == [14]
    assert s.test["timestamp"].tolist() == [15, 16]
    assert len(s.train) == 17  # at least 16: the cut moved later


def test_shuffle_gives_same_period_contents():
    ts = [1, 2, 3, 4, 5, 6, 7, 8, 8, 9, 9, 9, 10, 11, 12, 13, 13, 14, 15, 16]
    ratings = make(ts)
    shuffled = ratings.sample(frac=1, random_state=3)
    a, b = time_split(ratings), time_split(shuffled)
    for pa, pb in ((a.train, b.train), (a.val, b.val), (a.test, b.test)):
        assert sorted(pa["item_idx"]) == sorted(pb["item_idx"])


@pytest.mark.parametrize("n, expected", [(10, (8, 1, 1)), (20, (16, 2, 2)), (30, (24, 3, 3))])
def test_cut_positions_ceil_minus_one(n, expected):
    s = time_split(make(list(range(n))))
    assert (len(s.train), len(s.val), len(s.test)) == expected


def test_float_just_over_integer_is_exact():
    # 0.7 * 10 == 7.000000000000001 in floats: a float ceil would give 8 rows.
    s = time_split(make(list(range(10))), train_frac=0.7, val_frac=0.2)
    assert (len(s.train), len(s.val), len(s.test)) == (7, 2, 1)


def test_indices_stay_global():
    ratings = make(list(range(20)))
    s = time_split(ratings)
    for p in (s.train, s.val, s.test):
        assert p["user_idx"].tolist() == ratings.loc[p.index, "user_idx"].tolist()
        assert p["item_idx"].tolist() == ratings.loc[p.index, "item_idx"].tolist()
    assert s.test["user_idx"].min() >= 100


@pytest.mark.parametrize(
    "kwargs, match",
    [
        ({"train_frac": 0.0}, "fractions must be in"),
        ({"val_frac": 1.0}, "fractions must be in"),
        ({"train_frac": 0.9, "val_frac": 0.1}, "must be below 1"),
    ],
)
def test_bad_fractions(kwargs, match):
    with pytest.raises(ValueError, match=match):
        time_split(make(list(range(20))), **kwargs)


def test_empty_input():
    with pytest.raises(ValueError, match="no ratings"):
        time_split(make([]))


def test_empty_period():
    with pytest.raises(ValueError, match="empty"):
        time_split(make([5] * 10))

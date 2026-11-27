import numpy as np
import pandas as pd
import pytest

from movie_recommender.split import (
    RELEVANT_MIN_RATING,
    Split,
    evaluation_set,
    render_split_markdown,
    time_split,
)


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
    ts = [1, 2, 3, 4, 5, 6, 7, 8, 8, 9, 9, 9, 10, 11, 12, 13, 13, 14, 14, 15]
    # n=20: train pos 15 -> 13, val pos 17 -> 14
    s = time_split(make(ts))
    assert s.train["timestamp"].max() == 13
    assert (s.train["timestamp"] == 13).sum() == 2
    assert s.val["timestamp"].tolist() == [14, 14]
    assert s.test["timestamp"].tolist() == [15]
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
    # (0.1 + 0.2) * 10 == 3.0000000000000004 in floats: a float ceil would cut
    # at 4 rows and give (1, 3, 6); exact arithmetic gives (1, 2, 7).
    s = time_split(make(list(range(10))), train_frac=0.1, val_frac=0.2)
    assert (len(s.train), len(s.val), len(s.test)) == (1, 2, 7)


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
        ({"train_frac": 1.0}, "fractions must be in"),
        ({"val_frac": 0.0}, "fractions must be in"),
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


def rows(triples):
    return pd.DataFrame(triples, columns=["user_idx", "item_idx", "rating"]).assign(timestamp=1)


# Train has users {1, 2, 3} and items {10, 11, 12, 13}.
TRAIN = rows([(3, 12, 1), (1, 10, 1), (2, 11, 1), (1, 13, 1)])
# The period: user 4, 5 and items 14, 15, 16 are cold; shuffled on purpose.
PERIOD = rows(
    [
        (4, 16, 2),
        (2, 12, 4),
        (1, 10, 5),
        (5, 10, 5),
        (1, 14, 5),
        (3, 10, 2),
        (1, 10, 4),
        (4, 11, 1),
        (2, 13, 3),
        (5, 15, 4),
        (1, 11, 3),
        (2, 11, 5),
        (4, 10, 5),
        (5, 16, 3),
        (4, 12, 2),
        (4, 13, 2),
    ]
)


def test_threshold_constant():
    assert RELEVANT_MIN_RATING == 4


def test_relevant_pairs_users_and_dtype():
    ev = evaluation_set(PERIOD, TRAIN)
    assert list(ev.relevant.columns) == ["user_idx", "item_idx"]
    # rating 3 out, 4 in (boundary), duplicate (1, 10) once, cold user/item rows out.
    assert ev.relevant.to_records(index=False).tolist() == [(1, 10), (2, 11), (2, 12)]
    assert ev.users.tolist() == [1, 2]


def test_counts_each_on_its_own_line():
    ev = evaluation_set(PERIOD, TRAIN)
    assert ev.n_ratings == 16
    assert ev.n_users_in_period == 5
    assert ev.n_items_in_period == 7
    assert ev.n_users_cold == 2
    assert ev.n_items_cold == 3
    assert ev.n_ratings_cold == 9
    assert ev.n_relevant_raw == 8
    assert ev.n_relevant_dropped == 4
    assert ev.n_users_without_relevant == 1


DAY = 86_400


def test_render_split_markdown_exact():
    # 20 ratings, one per day starting 2000-01-01 UTC (timestamp 946684800).
    base = 946_684_800
    ratings = pd.DataFrame(
        {
            "user_idx": [0, 1] * 10,
            "item_idx": list(range(20)),
            "rating": [5] * 20,
            "timestamp": [base + i * DAY for i in range(20)],
        }
    )
    s = time_split(ratings)
    out = render_split_markdown(s, evaluation_set(s.val, s.train), evaluation_set(s.test, s.train))
    assert out == (
        "| Period | Ratings | Share | First day (UTC) | Last day (UTC) |\n"
        "| --- | ---: | ---: | --- | --- |\n"
        "| Train | 16 | 80.0% | 2000-01-01 | 2000-01-16 |\n"
        "| Validation | 2 | 10.0% | 2000-01-17 | 2000-01-18 |\n"
        "| Test | 2 | 10.0% | 2000-01-19 | 2000-01-20 |\n"
        "\n"
        "Validation, against train:\n"
        "\n"
        "| Measure | Value |\n"
        "| --- | ---: |\n"
        "| Ratings | 2 |\n"
        "| Users | 2 |\n"
        "| Users not in train | 0 |\n"
        "| Items | 2 |\n"
        "| Items not in train | 2 |\n"
        "| Ratings by a user or on an item not in train | 2 |\n"
        "| Ratings of 4 or more | 2 |\n"
        "| of which dropped (user or item not in train) | 2 |\n"
        "| Users in train with no relevant rating left | 2 |\n"
        "| Users scored | 0 |\n"
        "\n"
        "Test, against train:\n"
        "\n"
        "| Measure | Value |\n"
        "| --- | ---: |\n"
        "| Ratings | 2 |\n"
        "| Users | 2 |\n"
        "| Users not in train | 0 |\n"
        "| Items | 2 |\n"
        "| Items not in train | 2 |\n"
        "| Ratings by a user or on an item not in train | 2 |\n"
        "| Ratings of 4 or more | 2 |\n"
        "| of which dropped (user or item not in train) | 2 |\n"
        "| Users in train with no relevant rating left | 2 |\n"
        "| Users scored | 0 |\n"
    )


# A second period against the same TRAIN, with other counts than PERIOD:
# users 1, 2, 3, 6 (6 is cold); items 10-13 and 17, 18 (cold).
TEST_PERIOD = rows(
    [
        (1, 12, 5),
        (6, 10, 5),
        (2, 10, 4),
        (3, 13, 5),
        (1, 17, 1),
        (3, 11, 4),
        (6, 18, 3),
        (1, 10, 2),
        (6, 13, 5),
        (6, 12, 4),
    ]
)


def stamped(frame, first_day):
    """`frame` with one row per day from `first_day` after 2000-01-01 UTC."""
    days = np.arange(len(frame)) + first_day
    return frame.assign(timestamp=946_684_800 + days * DAY)


def test_render_with_distinct_counts_per_period():
    train, val, test = stamped(TRAIN, 0), stamped(PERIOD, 4), stamped(TEST_PERIOD, 20)
    out = render_split_markdown(
        Split(train=train, val=val, test=test),
        evaluation_set(val, train),
        evaluation_set(test, train),
    )
    assert out == (
        "| Period | Ratings | Share | First day (UTC) | Last day (UTC) |\n"
        "| --- | ---: | ---: | --- | --- |\n"
        "| Train | 4 | 13.3% | 2000-01-01 | 2000-01-04 |\n"
        "| Validation | 16 | 53.3% | 2000-01-05 | 2000-01-20 |\n"
        "| Test | 10 | 33.3% | 2000-01-21 | 2000-01-30 |\n"
        "\n"
        "Validation, against train:\n"
        "\n"
        "| Measure | Value |\n"
        "| --- | ---: |\n"
        "| Ratings | 16 |\n"
        "| Users | 5 |\n"
        "| Users not in train | 2 |\n"
        "| Items | 7 |\n"
        "| Items not in train | 3 |\n"
        "| Ratings by a user or on an item not in train | 9 |\n"
        "| Ratings of 4 or more | 8 |\n"
        "| of which dropped (user or item not in train) | 4 |\n"
        "| Users in train with no relevant rating left | 1 |\n"
        "| Users scored | 2 |\n"
        "\n"
        "Test, against train:\n"
        "\n"
        "| Measure | Value |\n"
        "| --- | ---: |\n"
        "| Ratings | 10 |\n"
        "| Users | 4 |\n"
        "| Users not in train | 1 |\n"
        "| Items | 6 |\n"
        "| Items not in train | 2 |\n"
        "| Ratings by a user or on an item not in train | 5 |\n"
        "| Ratings of 4 or more | 7 |\n"
        "| of which dropped (user or item not in train) | 3 |\n"
        "| Users in train with no relevant rating left | 0 |\n"
        "| Users scored | 3 |\n"
    )

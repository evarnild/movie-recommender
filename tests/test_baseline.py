import numpy as np
import pandas as pd
import pytest

from movie_recommender.baseline import popularity_ranking, recommend_popular


def frame(rows):
    return pd.DataFrame(rows, columns=["user_idx", "item_idx"])


# Item counts in TRAIN: item 3 -> 3 rows, item 1 -> 2, items 0 and 4 -> 1 each,
# items 2 and 5 unrated.
TRAIN = frame(
    [(0, 3), (1, 3), (2, 3), (0, 1), (1, 1), (0, 0), (2, 4)],
)


def test_ranking_orders_by_count_ties_by_lower_index_unrated_last():
    assert popularity_ranking(TRAIN, 6).tolist() == [3, 1, 0, 4, 2, 5]


def test_ranking_contains_every_item_once():
    ranking = popularity_ranking(TRAIN, 6)
    assert sorted(ranking.tolist()) == list(range(6))


def test_ranking_all_unrated_is_index_order():
    assert popularity_ranking(frame([]).astype(int), 3).tolist() == [0, 1, 2]


def test_ranking_returns_plain_int_array():
    assert np.issubdtype(popularity_ranking(TRAIN, 6).dtype, np.integer)


def test_recommend_skips_train_items_and_keeps_order():
    # user 0 saw 3, 1, 0 -> ranking [3, 1, 0, 4, 2, 5] leaves [4, 2, 5]
    recs = recommend_popular(TRAIN, np.array([0]), 2, 6)
    assert recs[0] == [4, 2]


def test_recommend_exactly_k_when_enough_unseen():
    recs = recommend_popular(TRAIN, np.array([1, 2]), 3, 6)
    assert recs[1] == [0, 4, 2]  # user 1 saw 3, 1
    assert recs[2] == [1, 0, 2]  # user 2 saw 3, 4
    assert all(len(r) == 3 for r in recs.values())


def test_recommend_fewer_than_k_unseen_returns_all_unseen():
    recs = recommend_popular(TRAIN, np.array([0]), 10, 6)
    assert recs[0] == [4, 2, 5]


def test_recommend_user_absent_from_train_has_seen_nothing():
    recs = recommend_popular(TRAIN, np.array([7]), 3, 6)
    assert recs[7] == [3, 1, 0]


def test_recommend_does_not_mask_items_outside_train():
    # User 0 may have rated item 5 in validation; only the train frame is
    # consulted, so item 5 stays recommendable.
    assert recommend_popular(TRAIN, np.array([0]), 10, 6)[0] == [4, 2, 5]


def test_recommend_keys_are_plain_ints():
    recs = recommend_popular(TRAIN, np.array([0, 1]), 2, 6)
    assert all(type(u) is int for u in recs)
    assert all(type(i) is int for r in recs.values() for i in r)


def test_recommend_rejects_non_positive_k():
    with pytest.raises(ValueError, match="k"):
        recommend_popular(TRAIN, np.array([0]), 0, 6)


def test_ranking_tie_order_with_many_items():
    # 20 items, every third rated once: ties among 7 rated items and 12 unrated.
    # NumPy's default quicksort does not keep ties in index order (it reorders them even
    # in small arrays on NumPy 2.5), so the ranking needs kind="stable".
    train = frame([(0, item) for item in range(0, 20, 3)] + [(1, 5), (2, 5)])
    expected = [5] + [0, 3, 6, 9, 12, 15, 18] + [i for i in range(20) if i % 3 != 0 and i != 5]
    assert popularity_ranking(train, 20).tolist() == expected

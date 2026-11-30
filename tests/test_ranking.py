import numpy as np
import pandas as pd
import pytest

from movie_recommender.ranking import (
    positive_pairs,
    recommend_by_scores,
    sample_negatives,
    seen_matrix,
    top_k_masked,
    warm_items,
    warm_rows,
)


def _frame(users, items, ratings=None):
    ratings = [4] * len(users) if ratings is None else ratings
    return pd.DataFrame(
        {
            "user_idx": np.asarray(users, dtype=np.int64),
            "item_idx": np.asarray(items, dtype=np.int64),
            "rating": np.asarray(ratings, dtype=np.int64),
            "timestamp": np.zeros(len(users), dtype=np.int64),
        }
    )


# --- warm_rows (the one home of the cold rule) ---


def test_warm_rows_keeps_rows_with_user_and_item_in_train():
    train = _frame([0, 0, 1], [0, 1, 1])
    val = _frame([0, 1, 2, 0], [1, 0, 1, 5])  # (1, 0): both in train; (2, 1) new user; item 5 new
    kept = warm_rows(val, train)
    assert kept[["user_idx", "item_idx"]].values.tolist() == [[0, 1], [1, 0]]


def test_warm_rows_empty_when_nothing_is_warm():
    assert len(warm_rows(_frame([5], [5]), _frame([0], [0]))) == 0


# --- AC2 ---


def test_seen_matrix_marks_exactly_the_train_pairs_including_a_rating_of_one():
    train = _frame([0, 1, 1], [2, 0, 3], [1, 5, 3])
    seen = seen_matrix(train, 3, 4)
    expected = np.zeros((3, 4), dtype=bool)
    expected[0, 2] = expected[1, 0] = expected[1, 3] = True
    assert seen.dtype == bool
    assert (seen == expected).all()


def test_warm_items_ignores_items_only_in_validation():
    train = _frame([0, 1], [1, 3])
    val = _frame([0], [2])
    warm = warm_items(train, 5)
    assert warm.tolist() == [False, True, False, True, False]
    assert not warm[int(val["item_idx"].iloc[0])]


# --- AC3 ---


def test_top_k_masked_skips_seen_and_non_candidates_and_orders():
    scores = np.array([[0.1, 0.9, 0.5, 0.7, 0.8]])
    seen = np.array([[False, False, False, False, True]])  # 0.8 is seen
    candidate = np.array([True, False, True, True, True])  # 0.9 is a non-candidate
    assert top_k_masked(scores, seen, candidate, 2) == [[3, 2]]


def test_top_k_masked_tie_goes_to_lower_index():
    scores = np.array([[1.0, 2.0, 2.0, 2.0]])
    seen = np.zeros((1, 4), dtype=bool)
    assert top_k_masked(scores, seen, np.ones(4, dtype=bool), 2) == [[1, 2]]
    assert top_k_masked(scores, seen, np.ones(4, dtype=bool), 4) == [[1, 2, 3, 0]]


def test_top_k_masked_fewer_than_k_and_empty_row():
    scores = np.array([[3.0, 2.0, 1.0], [3.0, 2.0, 1.0]])
    seen = np.array([[True, False, True], [True, True, True]])
    assert top_k_masked(scores, seen, np.ones(3, dtype=bool), 5) == [[1], []]


def test_top_k_masked_negative_infinity_scores_still_rank_when_eligible():
    scores = np.array([[-np.inf, -np.inf, 0.0]])
    seen = np.array([[False, False, True]])
    assert top_k_masked(scores, seen, np.ones(3, dtype=bool), 2) == [[0, 1]]


# --- AC4 ---


def test_recommend_by_scores_maps_rows_to_users():
    train = _frame([0, 1, 2, 2], [0, 1, 2, 3], [5, 1, 4, 4])
    # item 4 is cold (no train row) and has the best score for everybody
    scores = np.array(
        [
            [9.0, 1.0, 2.0, 3.0, 99.0],  # user 2: items 2, 3 seen; best unmasked is 0
            [1.0, 9.0, 8.0, 3.0, 99.0],  # user 0: item 0 seen; item 1 is best
        ]
    )
    rec = recommend_by_scores(scores, np.array([2, 0]), train, 3, 5, 2)
    assert rec == {2: [0, 1], 0: [1, 2]}


def test_recommend_by_scores_uses_the_mask_of_each_user_not_the_first_row():
    train = _frame([0, 1], [0, 1], [1, 5])
    scores = np.array([[5.0, 4.0, 1.0], [5.0, 4.0, 1.0]])
    rec = recommend_by_scores(scores, np.array([0, 1]), train, 2, 3, 1)
    assert rec == {0: [1], 1: [0]}


def test_recommend_by_scores_rejects_misaligned_rows_and_bad_k():
    train = _frame([0], [0])
    with pytest.raises(ValueError, match="scores must be"):
        recommend_by_scores(np.zeros((2, 3)), np.array([0]), train, 1, 3, 1)
    with pytest.raises(ValueError, match="scores must be"):
        recommend_by_scores(np.zeros((1, 2)), np.array([0]), train, 1, 3, 1)
    with pytest.raises(ValueError, match="k must"):
        recommend_by_scores(np.zeros((1, 3)), np.array([0]), train, 1, 3, 0)


def test_top_k_masked_rejects_mismatched_shapes():
    scores, seen = np.zeros((1, 3)), np.zeros((1, 3), dtype=bool)
    with pytest.raises(ValueError, match="do not agree"):
        top_k_masked(scores, seen, np.ones(2, dtype=bool), 1)
    with pytest.raises(ValueError, match="do not agree"):
        top_k_masked(scores, np.zeros((1, 2), dtype=bool), np.ones(3, dtype=bool), 1)


# --- AC5 ---


def test_positive_pairs_keeps_four_and_five_in_row_order():
    train = _frame([3, 1, 2, 1, 0], [0, 5, 2, 7, 1], [5, 3, 4, 1, 4])
    users, items = positive_pairs(train)
    assert users.tolist() == [3, 2, 0]
    assert items.tolist() == [0, 2, 1]
    assert users.dtype == np.int64 and items.dtype == np.int64


# --- AC6 ---


def _rated_all_but_two():
    train = _frame([0] * 6, [0, 1, 2, 3, 4, 5], [1, 5, 3, 4, 2, 1])  # user 0: items 6, 7 free
    return seen_matrix(train, 2, 8)


def test_sample_negatives_never_returns_a_rated_item_and_hits_both_free_ones():
    rated = _rated_all_but_two()
    rated[1, 3] = True  # user 1 has rated one item
    users = np.zeros(2000, dtype=np.int64)
    drawn = sample_negatives(users, rated, np.random.default_rng(0))
    assert drawn.shape == (2000,)
    assert set(drawn.tolist()) == {6, 7}
    for free in (6, 7):  # uniform over the free items, the last index included
        assert 0.45 * 2000 <= (drawn == free).sum() <= 0.55 * 2000
    other = sample_negatives(np.ones(2000, dtype=np.int64), rated, np.random.default_rng(0))
    assert not rated[1, other].any()


def test_sample_negatives_is_seeded():
    rated = _rated_all_but_two()
    users = np.zeros(200, dtype=np.int64)
    a = sample_negatives(users, rated, np.random.default_rng(1))
    b = sample_negatives(users, rated, np.random.default_rng(1))
    c = sample_negatives(users, rated, np.random.default_rng(2))
    assert a.tolist() == b.tolist()
    assert a.tolist() != c.tolist()


def test_sample_negatives_user_who_rated_everything_raises():
    rated = np.ones((2, 3), dtype=bool)
    rated[1, 0] = False
    with pytest.raises(ValueError, match="rated every item"):
        sample_negatives(np.array([1, 0]), rated, np.random.default_rng(0))


def test_sample_negatives_empty_input():
    empty = np.array([], dtype=np.int64)
    drawn = sample_negatives(empty, np.zeros((1, 3), dtype=bool), np.random.default_rng(0))
    assert len(drawn) == 0


def test_top_k_masked_rejects_seen_with_fewer_rows_than_scores():
    with pytest.raises(ValueError, match="do not agree"):
        top_k_masked(np.zeros((2, 3)), np.zeros((1, 3), dtype=bool), np.ones(3, dtype=bool), 1)

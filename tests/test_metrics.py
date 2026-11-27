from math import log2

import numpy as np
import pytest

from movie_recommender.metrics import (
    intra_list_diversity,
    ndcg_at_k,
    popularity_share,
    recall_at_k,
)

# AC1: recall divides by |relevant|, counts hits in the first k only.


def test_recall_hand_value():
    assert recall_at_k([5, 2, 9], {2, 9, 7, 8}, 3) == 0.5


def test_recall_k_smaller_than_list_truncates():
    assert recall_at_k([5, 2, 9], {2, 9, 7, 8}, 2) == 0.25


def test_recall_k_larger_than_list_is_not_padded():
    assert recall_at_k([5, 2, 9], {2, 9, 7, 8}, 10) == 0.5


def test_recall_hit_just_beyond_k_not_counted():
    assert recall_at_k([1, 2, 3, 9], {9, 7}, 3) == 0.0


def test_recall_accepts_numpy_array():
    assert recall_at_k(np.array([5, 2, 9]), {2}, 3) == 1.0


def test_recall_empty_relevant_raises():
    with pytest.raises(ValueError, match="relevant"):
        recall_at_k([1], set(), 3)


# AC2: NDCG, 1-based rank, IDCG over min(k, |relevant|).


def test_ndcg_hits_at_ranks_1_and_3():
    dcg = 1 + 1 / log2(4)
    idcg = 1 + 1 / log2(3) + 1 / log2(4)
    assert ndcg_at_k([1, 2, 3], {1, 3, 7, 8}, 3) == pytest.approx(dcg / idcg, abs=1e-6)
    assert ndcg_at_k([1, 2, 3], {1, 3, 7, 8}, 3) == pytest.approx(0.703915, abs=1e-6)


def test_ndcg_ideal_uses_min_k_and_relevant():
    # one relevant item, found at rank 1: perfect even though k = 5
    assert ndcg_at_k([4, 1, 2], {4}, 5) == pytest.approx(1.0)


def test_ndcg_perfect_is_one_and_none_is_zero():
    assert ndcg_at_k([1, 2, 3], {1, 2, 3}, 3) == pytest.approx(1.0)
    assert ndcg_at_k([1, 2, 3], {1, 2, 3, 9}, 3) == pytest.approx(1.0)
    assert ndcg_at_k([4, 5, 6], {1, 2, 3}, 3) == 0.0


def test_ndcg_earlier_hit_scores_higher():
    assert ndcg_at_k([1, 2], {1, 9}, 2) > ndcg_at_k([2, 1], {1, 9}, 2)


def test_ndcg_rank_is_one_based():
    # single hit at rank 2 of 3, one relevant item: 1 / log2(3)
    assert ndcg_at_k([5, 1, 6], {1}, 3) == pytest.approx(1 / log2(3), abs=1e-9)


def test_ndcg_hit_beyond_k_not_counted():
    assert ndcg_at_k([1, 2, 3, 9], {9}, 3) == 0.0


def test_ndcg_empty_relevant_raises():
    with pytest.raises(ValueError, match="relevant"):
        ndcg_at_k([1], [], 3)


# AC3: Jaccard diversity on a 4-item genre fixture.
#   item 0: {0,1}   item 1: {0,1}   item 2: {2,3}   item 3: {} (no genre)
#   item 4: {} (no genre)  item 5: {0,2}
GENRES = np.array(
    [
        [1, 1, 0, 0],
        [1, 1, 0, 0],
        [0, 0, 1, 1],
        [0, 0, 0, 0],
        [0, 0, 0, 0],
        [1, 0, 1, 0],
    ],
    dtype=np.uint8,
)


def test_diversity_identical_genres_is_zero():
    assert intra_list_diversity([0, 1], GENRES, 2) == 0.0


def test_diversity_disjoint_genres_is_one():
    assert intra_list_diversity([0, 2], GENRES, 2) == 1.0


def test_diversity_partial_overlap_is_hand_fraction():
    # {0,1} vs {0,2}: intersection 1, union 3 -> distance 2/3
    assert intra_list_diversity([0, 5], GENRES, 2) == pytest.approx(2 / 3)


def test_diversity_mean_over_pairs_of_three():
    # pairs: (0,5) = 2/3, (0,2) = 1, (5,2) = 1 - 1/3 = 2/3
    assert intra_list_diversity([0, 5, 2], GENRES, 3) == pytest.approx((2 / 3 + 1 + 2 / 3) / 3)


def test_diversity_two_empty_genre_sets_have_distance_zero():
    assert intra_list_diversity([3, 4], GENRES, 2) == 0.0


def test_diversity_empty_vs_nonempty_is_one():
    assert intra_list_diversity([3, 0], GENRES, 2) == 1.0


def test_diversity_short_lists_are_zero():
    assert intra_list_diversity([0], GENRES, 3) == 0.0
    assert intra_list_diversity([], GENRES, 3) == 0.0


def test_diversity_uses_first_k_only():
    assert intra_list_diversity([0, 1, 2], GENRES, 2) == 0.0


# AC4: popularity share.


def test_share_one_of_four():
    assert popularity_share([7, 1, 8, 9], {1, 2}, 4) == 0.25


def test_share_counts_first_k_only():
    assert popularity_share([7, 1, 2, 2], {1, 2}, 2) == 0.5


def test_share_empty_list_is_zero():
    assert popularity_share([], {1, 2}, 3) == 0.0


def test_share_short_list_divides_by_its_length():
    assert popularity_share([1, 9], {1}, 10) == 0.5

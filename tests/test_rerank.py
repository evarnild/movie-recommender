import numpy as np
import pytest

from movie_recommender.metrics import intra_list_diversity
from movie_recommender.rerank import (
    cosine_similarity,
    jaccard_similarity,
    mmr_rerank,
    normalise_scores,
    rerank_users,
)

# --- normalise_scores (AC1) ---


def test_normalise_is_min_max():
    assert normalise_scores([3.0, 1.0, 2.0, 5.0]).tolist() == [0.5, 0.0, 0.25, 1.0]


def test_normalise_all_equal_gives_ones():
    assert normalise_scores([2.5, 2.5, 2.5]).tolist() == [1.0, 1.0, 1.0]


def test_normalise_rejects_empty_and_2d():
    for bad in ([], [[1.0, 2.0]]):
        with pytest.raises(ValueError, match="non-empty 1-D"):
            normalise_scores(bad)


def test_normalise_single_element_is_one():
    assert normalise_scores([-4.0]).tolist() == [1.0]


def test_normalise_negative_scores_and_scale_invariance():
    a = normalise_scores([-3.0, -1.0, -2.0])
    assert a.tolist() == [0.0, 1.0, 0.5]
    assert np.allclose(normalise_scores([-30.0, -10.0, -20.0]), a)


# --- jaccard_similarity (AC2) ---


def _genres():
    g = np.zeros((6, 19), dtype=np.int64)
    g[0, [0, 1]] = 1  # {0,1}
    g[1, [0, 1]] = 1  # identical to item 0
    g[2, [1, 2, 3]] = 1  # shares {1} with item 0: 1/4
    g[3, [5]] = 1  # disjoint from items 0..2
    # items 4 and 5 have no genre at all
    return g


def test_jaccard_hand_values_in_the_order_of_items():
    sim = jaccard_similarity(_genres(), [2, 0, 3, 1])  # item2, item0, item3, item1
    expected = np.array(
        [
            [1.0, 0.25, 0.0, 0.25],
            [0.25, 1.0, 0.0, 1.0],
            [0.0, 0.0, 1.0, 0.0],
            [0.25, 1.0, 0.0, 1.0],
        ]
    )
    assert sim.shape == (4, 4)
    assert np.allclose(sim, expected)


def test_jaccard_is_symmetric_with_unit_diagonal_and_empty_union_is_one():
    sim = jaccard_similarity(_genres(), [4, 0, 5, 3])
    assert np.array_equal(sim, sim.T)
    assert np.diag(sim).tolist() == [1.0] * 4
    assert sim[0, 2] == 1.0  # both empty
    assert sim[0, 1] == 0.0  # empty vs non-empty


def test_one_minus_jaccard_is_the_distance_of_intra_list_diversity():
    genres = _genres()
    items = [0, 2, 3, 4, 1]
    sim = jaccard_similarity(genres, items)
    for a in range(len(items)):
        for b in range(a + 1, len(items)):
            distance = intra_list_diversity([items[a], items[b]], genres, 2)
            assert 1 - sim[a, b] == pytest.approx(distance)


# --- cosine_similarity (AC3) ---


def test_cosine_hand_values():
    vectors = np.array([[1.0, 0.0], [3.0, 0.0], [0.0, 2.0], [1.0, 1.0], [0.0, 0.0]])
    sim = cosine_similarity(vectors, [3, 1, 2])
    root = 1 / np.sqrt(2)
    expected = np.array([[1.0, root, root], [root, 1.0, 0.0], [root, 0.0, 1.0]])
    assert np.allclose(sim, expected)


def test_cosine_zero_vector_is_zero_with_others_and_one_with_itself():
    vectors = np.array([[1.0, 2.0], [0.0, 0.0], [2.0, -1.0]])
    sim = cosine_similarity(vectors, [1, 0, 2])
    assert sim[0, 1] == 0.0 and sim[0, 2] == 0.0
    assert np.diag(sim).tolist() == [1.0] * 3


def test_cosine_fraction_and_symmetry():
    vectors = np.array([[1.0, 2.0, 2.0], [2.0, 1.0, 0.0]])
    sim = cosine_similarity(vectors, [0, 1])
    assert sim[0, 1] == pytest.approx(4 / (3 * np.sqrt(5)))
    assert np.allclose(sim, sim.T)


# --- mmr_rerank (AC4, AC6) ---

TOY_SCORES = [1.0, 0.8, 0.6, 0.2, 0.0]  # already span [0, 1], so relevance = scores
TOY_SIM = np.array(
    [
        [1.0, 0.9, 0.6, 0.1, 0.5],
        [0.9, 1.0, 0.9, 0.0, 0.0],
        [0.6, 0.9, 1.0, 0.5, 0.0],
        [0.1, 0.0, 0.5, 1.0, 0.0],
        [0.5, 0.0, 0.0, 0.0, 1.0],
    ]
)


def test_toy_example_differs_from_the_top_three_and_uses_the_max_penalty():
    # lam = 0.5. Round 1: c0. Round 2 (penalty = sim to c0):
    #   c1 .4-.45=-.05, c2 .3-.3=0, c3 .1-.05=.05, c4 -.25 -> c3.
    # Round 3 (penalty = max over c0 and c3): c1 .4-.45=-.05, c2 .3-.3=0 (max .6),
    #   c4 -.25 -> c2. With the mean of the two similarities c1 would win (.175 vs
    #   .025), and with their sum too (-.05 vs -.25).
    candidates = [10, 11, 12, 13, 14]
    assert mmr_rerank(candidates, TOY_SCORES, TOY_SIM, 3, 0.5) == [10, 13, 12]


def test_first_pick_below_one_is_the_top_relevance_candidate():
    for lam in (0.0, 0.3, 0.99):
        assert mmr_rerank([4, 5, 6, 7, 8], TOY_SCORES, TOY_SIM, 2, lam)[0] == 4


def test_lambda_one_is_the_plain_top_k_whatever_the_similarity():
    candidates = [9, 8, 7, 6, 5]
    reordering = 1 - np.eye(5)
    nan = np.full((5, 5), np.nan)
    some_nan = np.ones((5, 5))
    some_nan[2:, 0] = np.nan  # read but never used at lam = 1, so no candidate may be skipped
    for sim in (TOY_SIM, reordering, nan, some_nan):
        assert mmr_rerank(candidates, TOY_SCORES, sim, 4, 1.0) == [9, 8, 7, 6]
    # the same matrix does change the order below 1.0
    assert mmr_rerank(candidates, TOY_SCORES, TOY_SIM, 4, 0.5) != [9, 8, 7, 6]


def test_lambda_zero_picks_the_most_dissimilar_after_the_first():
    sim = np.array([[1.0, 0.9, 0.1], [0.9, 1.0, 0.5], [0.1, 0.5, 1.0]])
    assert mmr_rerank([0, 1, 2], [1.0, 0.5, 0.0], sim, 3, 0.0) == [0, 2, 1]


def test_ties_go_to_the_earlier_position_not_the_lower_item_index():
    sim = np.zeros((4, 4))
    # c1 and c2 tie at 0.25 after c0; their item ids are 5 then 3
    assert mmr_rerank([7, 5, 3, 9], [1.0, 0.5, 0.5, 0.0], sim, 3, 0.5) == [7, 5, 3]


def test_all_equal_scores_keep_the_candidate_order_with_no_similarity():
    assert mmr_rerank([4, 2, 9], [3.0, 3.0, 3.0], np.zeros((3, 3)), 3, 0.5) == [4, 2, 9]


def test_equal_scores_let_the_penalty_decide():
    sim = np.array([[1.0, 0.9, 0.1], [0.9, 1.0, 0.2], [0.1, 0.2, 1.0]])
    assert mmr_rerank([0, 1, 2], [2.0, 2.0, 2.0], sim, 2, 0.5) == [0, 2]


def test_negative_similarity_is_a_bonus_not_clamped_to_zero():
    sim = np.array([[1.0, -0.8, 0.0], [-0.8, 1.0, 0.0], [0.0, 0.0, 1.0]])
    # c1 (rel .5): .25 + .4 = .65; c2 (rel .6): .3 - 0 = .3
    assert mmr_rerank([0, 1, 2], [1.0, 0.5, 0.6], sim, 2, 0.5) == [0, 1]


def test_fewer_candidates_than_k_returns_them_all():
    out = mmr_rerank([3, 4], [1.0, 0.0], np.eye(2), 10, 0.5)
    assert sorted(out) == [3, 4] and len(out) == 2


def test_result_has_k_distinct_plain_ints():
    out = mmr_rerank(list(np.arange(5)), TOY_SCORES, TOY_SIM, 4, 0.7)
    assert len(out) == 4 and len(set(out)) == 4
    assert all(type(i) is int for i in out)


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"lam": -0.1}, "lam must be in"),
        ({"lam": 1.1}, "lam must be in"),
        ({"k": 0}, "k must be at least 1"),
        ({"candidates": []}, "candidates must not be empty"),
        ({"scores": [1.0, 0.5]}, "2 scores for 5 candidates"),
        ({"scores": [1.0]}, "1 scores for 5 candidates"),
        ({"similarity": np.eye(4)}, "similarity must be"),
        ({"similarity": np.ones((5, 4))}, "similarity must be"),
    ],
)
def test_invalid_arguments_raise(kwargs, message):
    args = {
        "candidates": [0, 1, 2, 3, 4],
        "scores": TOY_SCORES,
        "similarity": TOY_SIM,
        "k": 3,
        "lam": 0.5,
    }
    args.update(kwargs)
    with pytest.raises(ValueError, match=message):
        mmr_rerank(**args)


def test_lambda_bounds_are_inclusive():
    assert len(mmr_rerank([0, 1, 2, 3, 4], TOY_SCORES, TOY_SIM, 2, 0.0)) == 2
    assert len(mmr_rerank([0, 1, 2, 3, 4], TOY_SCORES, TOY_SIM, 2, 1.0)) == 2


# --- the checkpoint: diversity rises as lambda falls (AC5) ---


def test_diversity_rises_as_lambda_falls_on_a_toy_example():
    genres = np.zeros((6, 19), dtype=np.int64)
    genres[0, 0] = genres[1, 0] = 1
    genres[2, [0, 1]] = 1
    genres[3, 2] = genres[4, 3] = genres[5, 4] = 1
    candidates = [0, 1, 2, 3, 4, 5]
    scores = [1.0, 0.95, 0.92, 0.6, 0.4, 0.0]
    sim = jaccard_similarity(genres, candidates)
    sweep = [1.0, 0.9, 0.8, 0.7, 0.6, 0.5]
    diversity = [
        intra_list_diversity(mmr_rerank(candidates, scores, sim, 3, lam), genres, 3)
        for lam in sweep
    ]
    assert diversity[-1] > diversity[0]
    assert all(b >= a for a, b in zip(diversity, diversity[1:], strict=False))


# --- rerank_users (AC7) ---


def test_rerank_users_returns_each_users_list_with_per_user_normalisation():
    genres = _genres()
    seen_calls = []

    def similarity_of(candidates):
        seen_calls.append(list(candidates))
        return jaccard_similarity(genres, candidates)

    data = {
        7: ([0, 1, 2, 3], [4.0, 3.5, 3.0, 0.0]),
        2: ([3, 2, 1, 0], [40.0, 30.0, 20.0, 0.0]),
        5: ([0, 1, 2, 3], [0.4, 0.35, 0.3, 0.0]),  # user 7's scores, scaled
    }
    out = rerank_users(data, similarity_of, 3, 0.5)
    assert list(out) == [7, 2, 5]
    assert seen_calls == [[0, 1, 2, 3], [3, 2, 1, 0], [0, 1, 2, 3]]
    assert out[7] == out[5]
    assert out[7] != [0, 1, 2]  # items 0 and 1 are identical, so the penalty bites
    assert out[2] != out[7]
    # hand check of user 7 (lam .5, relevance 1, .875, .75, 0): c0; then c1 -.0625,
    # c2 .375-.125=.25, c3 0 -> c2; then c1 -.0625, c3 0 -> c3
    assert out[7] == [0, 2, 3]


def test_rerank_users_lambda_one_is_the_candidate_prefix():
    data = {1: ([5, 4, 3, 2], [1.0, 0.9, 0.2, 0.1])}
    out = rerank_users(data, lambda c: np.ones((len(c), len(c))), 2, 1.0)
    assert out == {1: [5, 4]}

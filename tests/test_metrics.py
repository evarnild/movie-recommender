from math import log2

import numpy as np
import pandas as pd
import pytest

from movie_recommender.metrics import (
    Metrics,
    evaluate,
    intra_list_diversity,
    ndcg_at_k,
    popularity_share,
    recall_at_k,
    relevant_by_user,
    render_mmr_markdown,
    render_ranking_markdown,
    render_results_markdown,
    top_decile_items,
)
from movie_recommender.split import EvalSet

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
    assert ndcg_at_k([1, 2, 3], {1, 3, 7, 8}, 3) == pytest.approx(0.703918, abs=1e-6)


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


# AC5: evaluate on 3 users, k = 3, a 10-item catalogue (items 6-9 are never
# recommended), genres from GENRES2, popular = {0, 3}. Hand values:
#   recall    (2/4 + 1 + 0) / 3                          = 0.5
#   ndcg      (0.703918 + 1/log2(3) + 0) / 3             = 0.444949
#   coverage  {0,1,2,3,4,5} / 10                         = 0.6
#   diversity (7/9 + 1 + 5/9) / 3                        = 7/9
#   popularity (1/3 + 1/2 + 1/3) / 3                     = 7/18
GENRES2 = np.zeros((10, 4), dtype=np.uint8)
GENRES2[0, [0, 1]] = 1
GENRES2[1, [0, 2]] = 1
GENRES2[2, [2, 3]] = 1
GENRES2[4, 1] = 1
GENRES2[5, 0] = 1

RECS = {0: [0, 1, 2], 1: [3, 4], 2: [5, 0, 1]}
RELEVANT = {0: {0, 2, 5, 6}, 1: {4}, 2: {7, 8}}
POPULAR = {0, 3}


@pytest.fixture
def metrics():
    return evaluate(RECS, RELEVANT, GENRES2, POPULAR, 10, 3)


def test_evaluate_recall(metrics):
    assert metrics.recall == pytest.approx(0.5)


def test_evaluate_ndcg(metrics):
    assert metrics.ndcg == pytest.approx((0.703918 + 1 / log2(3)) / 3, abs=1e-6)


def test_evaluate_coverage_uses_catalogue_size(metrics):
    assert metrics.coverage == pytest.approx(0.6)


def test_evaluate_diversity(metrics):
    assert metrics.diversity == pytest.approx(7 / 9)


def test_evaluate_popularity(metrics):
    assert metrics.popularity == pytest.approx(7 / 18)


def test_evaluate_counts_users(metrics):
    assert metrics.n_users == 3


def test_evaluate_coverage_counts_only_first_k():
    result = evaluate({0: [1, 2, 3, 4]}, {0: {1}}, GENRES2, POPULAR, 10, 2)
    assert result.coverage == pytest.approx(0.2)


def test_evaluate_user_missing_from_relevant_raises():
    with pytest.raises(ValueError, match="relevant"):
        evaluate({0: [1], 5: [2]}, {0: {1}}, GENRES2, POPULAR, 10, 3)


def test_evaluate_empty_set_raises():
    with pytest.raises(ValueError, match="empty"):
        evaluate({}, RELEVANT, GENRES2, POPULAR, 10, 3)


# AC6: the mapping and the top decile.


def test_relevant_by_user_groups_plain_ints():
    frame = pd.DataFrame({"user_idx": [4, 4, 9], "item_idx": [1, 7, 2]})
    result = relevant_by_user(frame)
    assert result == {4: {1, 7}, 9: {2}}
    assert all(type(u) is int for u in result)
    assert all(type(i) is int for items in result.values() for i in items)


def train_frame(item_idx):
    return pd.DataFrame({"user_idx": range(len(item_idx)), "item_idx": item_idx})


def test_decile_of_ten_items_is_one_item():
    assert top_decile_items(train_frame([3, 3, 5, 1]), 10) == {3}


def test_decile_of_eleven_items_is_two_items():
    assert top_decile_items(train_frame([3, 3, 5, 1]), 11) == {3, 1}


def test_decile_tie_goes_to_lower_index():
    assert top_decile_items(train_frame([7, 2, 7, 2]), 10) == {2}


def test_decile_counts_only_the_frame_given():
    train = train_frame([4, 4, 6])
    with_val = train_frame([4, 4, 6, 6, 6])
    assert top_decile_items(train, 10) == {4}
    assert top_decile_items(with_val, 10) == {6}


def test_decile_returns_plain_ints():
    assert all(type(i) is int for i in top_decile_items(train_frame([3]), 10))


# AC9: the Markdown block, exact string.


def test_render_results_markdown_exact():
    eval_set = EvalSet(
        relevant=pd.DataFrame({"user_idx": [], "item_idx": []}),
        users=np.arange(999),
        n_ratings=0,
        n_users_in_period=0,
        n_items_in_period=0,
        n_users_cold=12,
        n_items_cold=0,
        n_ratings_cold=0,
        n_relevant_raw=0,
        n_relevant_dropped=0,
        n_users_without_relevant=0,
    )
    result = Metrics(
        recall=0.12345, ndcg=0.5, coverage=0.0123, diversity=0.7, popularity=1.0, n_users=1234
    )
    assert render_results_markdown(result, 10, eval_set) == (
        "| Model | Recall@10 | NDCG@10 | Coverage | Diversity | Popularity "
        "| Users evaluated | Users dropped (not in train) |\n"
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |\n"
        "| popularity | 0.1235 | 0.5000 | 0.0123 | 0.7000 | 1.0000 | 1,234 | 12 |\n"
    )


# The ranking comparison block, exact string, three distinct rows.


def test_render_ranking_markdown_exact():
    eval_set = EvalSet(
        relevant=pd.DataFrame({"user_idx": [], "item_idx": []}),
        users=np.arange(999),
        n_ratings=0,
        n_users_in_period=0,
        n_items_in_period=0,
        n_users_cold=12,
        n_items_cold=0,
        n_ratings_cold=0,
        n_relevant_raw=0,
        n_relevant_dropped=0,
        n_users_without_relevant=0,
    )
    rows = {
        "popularity": Metrics(0.12345, 0.5, 0.0123, 0.7, 1.0, 1234),
        "MF (MSE)": Metrics(0.01, 0.02, 0.3, 0.4, 0.5, 1234),
        "MF (BPR)": Metrics(0.2, 0.25, 0.35, 0.45, 0.55, 1234),
    }
    assert render_ranking_markdown(rows, 10, eval_set) == (
        "| Model | Recall@10 | NDCG@10 | Coverage | Diversity | Popularity | Users evaluated |\n"
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |\n"
        "| popularity | 0.1235 | 0.5000 | 0.0123 | 0.7000 | 1.0000 | 1,234 |\n"
        "| MF (MSE) | 0.0100 | 0.0200 | 0.3000 | 0.4000 | 0.5000 | 1,234 |\n"
        "| MF (BPR) | 0.2000 | 0.2500 | 0.3500 | 0.4500 | 0.5500 | 1,234 |\n"
        "\n"
        "Users dropped (not in train): 12\n"
    )
    five = render_ranking_markdown(rows, 5, eval_set)
    assert five.splitlines()[0].startswith("| Model | Recall@5 | NDCG@5 | Coverage |")


# The MMR sweep block (AC8): exact string, two similarities, signed recall change.


def _eval_set(cold):
    return EvalSet(
        relevant=pd.DataFrame({"user_idx": [], "item_idx": []}),
        users=np.arange(999),
        n_ratings=0,
        n_users_in_period=0,
        n_items_in_period=0,
        n_users_cold=cold,
        n_items_cold=0,
        n_ratings_cold=0,
        n_relevant_raw=0,
        n_relevant_dropped=0,
        n_users_without_relevant=0,
    )


def test_render_mmr_markdown_exact():
    rows = [
        ("genre", 1.0, Metrics(0.1, 0.2, 0.3, 0.4, 0.5, 69)),
        ("genre", 0.5, Metrics(0.0871, 0.25, 0.35, 0.45, 0.55, 69)),
        ("embedding", 1.0, Metrics(0.1, 0.2, 0.3, 0.4, 0.5, 69)),
        ("embedding", 0.9, Metrics(0.1234, 0.21, 0.31, 0.41, 0.51, 69)),
        ("embedding", 0.5, Metrics(0.1, 0.22, 0.32, 0.42, 0.52, 69)),
    ]
    assert render_mmr_markdown(rows, 10, _eval_set(12)) == (
        "Similarity: genre\n"
        "\n"
        "| lambda | Recall@10 | NDCG@10 | Coverage | Diversity | Popularity "
        "| Recall change vs lambda = 1.0 (points) |\n"
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |\n"
        "| 1.0 | 0.1000 | 0.2000 | 0.3000 | 0.4000 | 0.5000 | +0.0 |\n"
        "| 0.5 | 0.0871 | 0.2500 | 0.3500 | 0.4500 | 0.5500 | -1.3 |\n"
        "\n"
        "Similarity: embedding\n"
        "\n"
        "| lambda | Recall@10 | NDCG@10 | Coverage | Diversity | Popularity "
        "| Recall change vs lambda = 1.0 (points) |\n"
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |\n"
        "| 1.0 | 0.1000 | 0.2000 | 0.3000 | 0.4000 | 0.5000 | +0.0 |\n"
        "| 0.9 | 0.1234 | 0.2100 | 0.3100 | 0.4100 | 0.5100 | +2.3 |\n"
        "| 0.5 | 0.1000 | 0.2200 | 0.3200 | 0.4200 | 0.5200 | +0.0 |\n"
        "\n"
        "Users evaluated: 69\n"
        "Users dropped (not in train): 12\n"
    )


def test_render_mmr_markdown_k_in_headers_and_negative_zero_shown_as_plus_zero():
    rows = [
        ("genre", 1.0, Metrics(0.5, 0.2, 0.3, 0.4, 0.5, 7)),
        ("genre", 0.9, Metrics(0.49999, 0.2, 0.3, 0.4, 0.5, 7)),
    ]
    text = render_mmr_markdown(rows, 5, _eval_set(0))
    assert "Recall@5 | NDCG@5" in text
    assert text.splitlines()[-4].endswith("| +0.0 |")
    assert "-0.0" not in text


def test_render_mmr_markdown_needs_a_lambda_one_row_per_similarity():
    rows = [("genre", 0.9, Metrics(0.5, 0.2, 0.3, 0.4, 0.5, 7))]
    with pytest.raises(ValueError):
        render_mmr_markdown(rows, 10, _eval_set(0))
    with pytest.raises(ValueError):
        render_mmr_markdown([], 10, _eval_set(0))

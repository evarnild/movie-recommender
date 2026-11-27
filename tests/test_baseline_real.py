from pathlib import Path

import pytest

from movie_recommender.baseline import recommend_popular
from movie_recommender.data import load_dataset
from movie_recommender.explore import BASELINE_BEGIN, BASELINE_END, K, baseline_block
from movie_recommender.metrics import evaluate, relevant_by_user, top_decile_items
from movie_recommender.split import evaluation_set, time_split

NOTES = Path(__file__).resolve().parents[1] / "notes" / "results.md"


@pytest.fixture(scope="module")
def dataset():
    return load_dataset()


@pytest.fixture(scope="module")
def run(dataset):
    split = time_split(dataset.ratings)
    val = evaluation_set(split.val, split.train)
    recommendations = recommend_popular(split.train, val.users, K, dataset.n_items)
    popular = top_decile_items(split.train, dataset.n_items)
    metrics = evaluate(
        recommendations,
        relevant_by_user(val.relevant),
        dataset.genres,
        popular,
        dataset.n_items,
        K,
    )
    return split, val, recommendations, popular, metrics


@pytest.mark.needs_data
def test_real_user_count_equals_validation_users(run):
    _, val, recommendations, _, metrics = run
    assert metrics.n_users == len(val.users) == len(recommendations)


@pytest.mark.needs_data
def test_real_metrics_lie_in_unit_interval(run):
    metrics = run[4]
    for value in (
        metrics.recall,
        metrics.ndcg,
        metrics.coverage,
        metrics.diversity,
        metrics.popularity,
    ):
        assert 0.0 <= value <= 1.0


@pytest.mark.needs_data
def test_real_no_seen_item_is_recommended(run):
    split, _, recommendations, _, _ = run
    seen = split.train.groupby("user_idx")["item_idx"].agg(set)
    for user, items in recommendations.items():
        assert len(items) == K
        assert not set(items) & seen.get(user, set())


@pytest.mark.needs_data
def test_real_top_decile_has_169_items(run):
    assert len(run[3]) == 169


@pytest.mark.needs_data
def test_notes_block_equals_generated_output(dataset):
    text = NOTES.read_text(encoding="utf-8")
    assert f"{BASELINE_BEGIN}\n{baseline_block(dataset)}{BASELINE_END}\n" in text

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
        metrics.mrr,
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
def test_committed_baseline_row_keeps_the_old_cells_and_adds_an_mrr_column_in_range():
    text = NOTES.read_text(encoding="utf-8")
    block = text.split(BASELINE_BEGIN + "\n", 1)[1].split(BASELINE_END, 1)[0]
    header, _, row = [
        [cell.strip() for cell in line.strip("|").split("|")] for line in block.splitlines()
    ]
    assert header[1:4] == ["Recall@10", "NDCG@10", "MRR@10"]
    # Recall, NDCG, Coverage, Diversity, Popularity, users evaluated, users dropped as
    # committed before MRR was added.
    assert row[0] == "popularity"
    assert row[1:3] + row[4:] == ["0.0961", "0.1117", "0.0434", "0.8271", "1.0000", "69", "116"]
    assert 0.0 <= float(row[3]) <= 1.0


@pytest.mark.needs_data
def test_notes_block_equals_generated_output(dataset):
    text = NOTES.read_text(encoding="utf-8")
    assert f"{BASELINE_BEGIN}\n{baseline_block(dataset)}{BASELINE_END}\n" in text

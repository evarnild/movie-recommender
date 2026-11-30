import dataclasses
from pathlib import Path

import numpy as np
import pytest

from movie_recommender.baseline import recommend_popular
from movie_recommender.data import load_dataset
from movie_recommender.explore import (
    BASELINE_BEGIN,
    BASELINE_END,
    RANK_BEGIN,
    RANK_END,
    K,
    model_recommendations,
    rank_block,
    split_and_val,
)
from movie_recommender.metrics import evaluate, relevant_by_user, top_decile_items
from movie_recommender.ranking import seen_matrix, warm_items
from movie_recommender.train import TrainConfig, load_model, train_bpr, train_mf

NOTES = Path(__file__).resolve().parents[1] / "notes" / "results.md"
FEW_EPOCHS = dataclasses.replace(TrainConfig(), max_epochs=5)


@pytest.fixture(scope="module")
def dataset():
    return load_dataset()


@pytest.fixture(scope="module")
def run(dataset, tmp_path_factory):
    split, val = split_and_val(dataset.ratings)
    folder = tmp_path_factory.mktemp("ckpt")
    args = (split.train, split.val, dataset.n_users, dataset.n_items, FEW_EPOCHS)
    train_mf(*args, folder / "mf.pt")
    train_bpr(*args, folder / "bpr.pt")
    return {
        "split": split,
        "val": val,
        "popularity": recommend_popular(split.train, val.users, K, dataset.n_items),
        "MF (MSE)": model_recommendations(
            load_model(folder / "mf.pt"), val.users, split.train, dataset
        ),
        "MF (BPR)": model_recommendations(
            load_model(folder / "bpr.pt"), val.users, split.train, dataset
        ),
    }


@pytest.mark.needs_data
def test_every_recommender_scores_the_same_users_as_the_baseline(run):
    users = {int(u) for u in run["val"].users}
    assert len(users) > 0
    for name in ("popularity", "MF (MSE)", "MF (BPR)"):
        assert set(run[name]) == users


@pytest.mark.needs_data
def test_no_train_item_is_recommended_and_every_item_is_warm(run, dataset):
    train = run["split"].train
    seen = seen_matrix(train, dataset.n_users, dataset.n_items)
    warm = warm_items(train, dataset.n_items)
    for name in ("popularity", "MF (MSE)", "MF (BPR)"):
        for user, items in run[name].items():
            assert len(items) == K and len(set(items)) == K
            assert not seen[user, items].any(), (name, user)
            assert warm[items].all(), (name, user)


@pytest.mark.needs_data
def test_metrics_are_fractions_and_the_popularity_row_equals_the_baseline(run, dataset):
    rows = {}
    for name in ("popularity", "MF (MSE)", "MF (BPR)"):
        rows[name] = evaluate(
            run[name],
            relevant_by_user(run["val"].relevant),
            dataset.genres,
            top_decile_items(run["split"].train, dataset.n_items),
            dataset.n_items,
            K,
        )
        m = rows[name]
        for value in (m.recall, m.ndcg, m.mrr, m.coverage, m.diversity, m.popularity):
            assert 0.0 <= value <= 1.0
    text = NOTES.read_text(encoding="utf-8")
    baseline = text.split(BASELINE_BEGIN + "\n", 1)[1].split(BASELINE_END, 1)[0]
    pop = rows["popularity"]
    row = (
        f"| popularity | {pop.recall:.4f} | {pop.ndcg:.4f} | {pop.mrr:.4f} | {pop.coverage:.4f} "
        f"| {pop.diversity:.4f} | {pop.popularity:.4f} | {pop.n_users} |"
    )
    assert row in baseline
    assert np.isclose(pop.popularity, 1.0)


# The five metric cells (Recall, NDCG, Coverage, Diversity, Popularity) committed before MRR
# was added; the MRR column went in between NDCG and Coverage and moved none of them.
OLD_CELLS = {
    "popularity": ["0.0961", "0.1117", "0.0434", "0.8271", "1.0000", "69"],
    "MF (MSE)": ["0.0467", "0.0584", "0.0999", "0.7988", "0.5884", "69"],
    "MF (BPR)": ["0.0874", "0.1187", "0.1243", "0.7934", "0.8391", "69"],
}


@pytest.mark.needs_data
def test_committed_rank_block_keeps_the_old_cells_and_adds_an_mrr_column_in_range():
    text = NOTES.read_text(encoding="utf-8")
    block = text.split(RANK_BEGIN + "\n", 1)[1].split(RANK_END, 1)[0]
    rows = {}
    for line in block.splitlines():
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if line.startswith("| ") and cells[0] in OLD_CELLS:
            rows[cells[0]] = cells
    header = [cell.strip() for cell in block.splitlines()[0].strip("|").split("|")]
    assert header[1:4] == ["Recall@10", "NDCG@10", "MRR@10"]
    assert set(rows) == set(OLD_CELLS)
    for name, old in OLD_CELLS.items():
        assert rows[name][1:3] + rows[name][4:] == old
        assert 0.0 <= float(rows[name][3]) <= 1.0
    assert "Users dropped (not in train): 116" in block


@pytest.mark.needs_data
def test_committed_block_equals_a_fresh_full_run(dataset, tmp_path):
    text = NOTES.read_text(encoding="utf-8")
    committed = text.split(RANK_BEGIN + "\n", 1)[1].split(RANK_END, 1)[0]
    fresh = rank_block(dataset, TrainConfig(), tmp_path / "mf.pt", tmp_path / "mf_bpr.pt")
    assert fresh == committed

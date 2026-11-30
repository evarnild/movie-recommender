import dataclasses
from pathlib import Path

import pytest
import torch

from movie_recommender.data import load_dataset
from movie_recommender.explore import (
    CANDIDATES,
    LAMBDAS,
    MMR_BEGIN,
    MMR_END,
    K,
    mmr_block,
    mmr_rows,
    model_recommendations,
    split_and_val,
)
from movie_recommender.metrics import evaluate, relevant_by_user, top_decile_items
from movie_recommender.ranking import seen_matrix, top_k_masked, warm_items
from movie_recommender.rerank import jaccard_similarity, rerank_users
from movie_recommender.train import TrainConfig, load_model, train_bpr

ROOT = Path(__file__).resolve().parents[1]
NOTES = ROOT / "notes" / "results.md"
FIGURE = ROOT / "notes" / "accuracy_vs_diversity.png"
FEW_EPOCHS = dataclasses.replace(TrainConfig(), max_epochs=5)


@pytest.fixture(scope="module")
def dataset():
    return load_dataset()


@pytest.fixture(scope="module")
def run(dataset, tmp_path_factory):
    split, val = split_and_val(dataset.ratings)
    path = tmp_path_factory.mktemp("ckpt") / "bpr.pt"
    train_bpr(split.train, split.val, dataset.n_users, dataset.n_items, FEW_EPOCHS, path)
    model = load_model(path)
    return {
        "split": split,
        "val": val,
        "model": model,
        "rows": mmr_rows(model, dataset, split, val),
    }


@pytest.mark.needs_data
def test_six_lambdas_per_similarity_with_metrics_in_range(run):
    for name in ("genre", "embedding"):
        lams = [lam for n, lam, _ in run["rows"] if n == name]
        assert lams == list(LAMBDAS) == [1.0, 0.9, 0.8, 0.7, 0.6, 0.5]
    for _, _, m in run["rows"]:
        for value in (m.recall, m.ndcg, m.mrr, m.coverage, m.diversity, m.popularity):
            assert 0.0 <= value <= 1.0
        assert m.n_users == len(run["val"].users)


@pytest.mark.needs_data
def test_lambda_one_is_the_plain_top_ten_of_the_bpr_model(run, dataset):
    plain = model_recommendations(run["model"], run["val"].users, run["split"].train, dataset)
    expected = evaluate(
        plain,
        relevant_by_user(run["val"].relevant),
        dataset.genres,
        top_decile_items(run["split"].train, dataset.n_items),
        dataset.n_items,
        K,
    )
    at_one = [m for _, lam, m in run["rows"] if lam == 1.0]
    assert at_one == [expected, expected]


@pytest.mark.needs_data
def test_genre_diversity_does_not_fall_between_lambda_one_and_half(run):
    genre = {lam: m for n, lam, m in run["rows"] if n == "genre"}
    assert genre[0.5].diversity >= genre[1.0].diversity


@pytest.mark.needs_data
def test_every_reranked_list_has_ten_warm_unseen_items(run, dataset):
    split, val, model = run["split"], run["val"], run["model"]
    with torch.no_grad():
        scores = model.score_items(torch.tensor(val.users, dtype=torch.int64)).numpy()
    seen = seen_matrix(split.train, dataset.n_users, dataset.n_items)
    warm = warm_items(split.train, dataset.n_items)
    lists = top_k_masked(scores, seen[val.users], warm, CANDIDATES)
    candidates = {
        int(u): (items, [float(scores[row, i]) for i in items])
        for row, (u, items) in enumerate(zip(val.users, lists, strict=True))
    }
    out = rerank_users(candidates, lambda c: jaccard_similarity(dataset.genres, c), K, 0.5)
    assert set(out) == {int(u) for u in val.users}
    for user, items in out.items():
        assert len(items) == K and len(set(items)) == K
        assert not seen[user, items].any() and warm[items].all()
        assert set(items) <= set(candidates[user][0])


@pytest.mark.needs_data
def test_committed_block_has_an_mrr_column_in_range_after_ndcg_in_every_row():
    text = NOTES.read_text(encoding="utf-8")
    block = text.split(MMR_BEGIN + "\n", 1)[1].split(MMR_END, 1)[0]
    cells = [
        [cell.strip() for cell in line.strip("|").split("|")]
        for line in block.splitlines()
        if line.startswith("|")
    ]
    headers = [row for row in cells if row[0] == "lambda"]
    rows = [row for row in cells if row[0] not in ("lambda", "---:")]
    assert len(headers) == 2 and len(rows) == 12
    assert all(h[1:4] == ["Recall@10", "NDCG@10", "MRR@10"] for h in headers)
    assert all(0.0 <= float(row[3]) <= 1.0 for row in rows)
    assert "Users evaluated: 69" in block and "Users dropped (not in train): 116" in block


@pytest.mark.needs_data
def test_committed_block_equals_a_fresh_full_run_and_the_figure_is_a_png(dataset, tmp_path):
    text = NOTES.read_text(encoding="utf-8")
    committed = text.split(MMR_BEGIN + "\n", 1)[1].split(MMR_END, 1)[0]
    fresh = mmr_block(dataset, TrainConfig(), tmp_path / "bpr.pt", tmp_path / "fig.png")
    assert fresh == committed
    assert FIGURE.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert (tmp_path / "fig.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")

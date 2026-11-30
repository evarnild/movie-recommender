"""`explore --mmr`: the diversity re-ranking sweep, on a small synthetic dataset (no real data)."""

import numpy as np
import pytest
import torch
from fixtures import write_movielens
from test_explore import _rich_ratings, first_hit_mrr, table_cells

from movie_recommender import explore as explore_module
from movie_recommender.config import checkpoint_dir, figure_path
from movie_recommender.data import load_dataset
from movie_recommender.explore import (
    MMR_BEGIN,
    MMR_END,
    RANK_BEGIN,
    RANK_END,
    main,
    model_recommendations,
)
from movie_recommender.metrics import (
    evaluate,
    relevant_by_user,
    render_mmr_markdown,
    top_decile_items,
)
from movie_recommender.model import MatrixFactorization
from movie_recommender.ranking import seen_matrix, warm_items
from movie_recommender.rerank import cosine_similarity, jaccard_similarity, mmr_rerank
from movie_recommender.split import evaluation_set, time_split
from movie_recommender.train import TrainConfig, load_model, train_bpr

TINY = TrainConfig(dim=2, lr=0.05, weight_decay=0.0, batch_size=8, max_epochs=2, patience=3)
SWEEP = [1.0, 0.9, 0.8, 0.7, 0.6, 0.5]
PNG = b"\x89PNG\r\n\x1a\n"


def _expected(dataset, split, val, tmp_path):
    """The sweep from public pieces and plain numpy, not from the code under test."""
    train_bpr(split.train, split.val, dataset.n_users, dataset.n_items, TINY, tmp_path / "e.pt")
    model = load_model(tmp_path / "e.pt")
    model.eval()
    with torch.no_grad():
        scores = model.score_items(torch.tensor(val.users, dtype=torch.int64)).numpy()
    seen = seen_matrix(split.train, dataset.n_users, dataset.n_items)
    warm = warm_items(split.train, dataset.n_items)
    candidates = {}
    for row, user in enumerate(val.users):
        eligible = np.flatnonzero(warm & ~seen[user])
        order = eligible[np.argsort(-scores[row, eligible], kind="stable")][:50]
        candidates[int(user)] = ([int(i) for i in order], [float(scores[row, i]) for i in order])
    vectors = model.item_emb.weight.detach().numpy()
    popular = top_decile_items(split.train, dataset.n_items)
    relevant = relevant_by_user(val.relevant)
    rows = []
    shown = []
    similarities = (
        ("genre", lambda c: jaccard_similarity(dataset.genres, c)),
        ("embedding", lambda c: cosine_similarity(vectors, c)),
    )
    for name, sim in similarities:
        for lam in SWEEP:
            recs = {u: mmr_rerank(c, s, sim(c), 10, lam) for u, (c, s) in candidates.items()}
            metrics = evaluate(recs, relevant, dataset.genres, popular, dataset.n_items, 10)
            rows.append((name, lam, metrics))
            shown.append(recs)
    return rows, model, shown, relevant


@pytest.fixture
def mmr_data(tmp_path, monkeypatch):
    data = tmp_path / "ml"
    data.mkdir()
    items = [
        (i, f"Item {i} (1990)", "01-Jan-1990", [i % 5, 5 + i % 7, 12 + i % 3 * (i % 2)])
        for i in range(1, 32)
    ]
    write_movielens(data, ratings=_rich_ratings(), items=items)
    monkeypatch.setenv("MOVIELENS_DIR", str(data))
    dataset = load_dataset(data)
    split = time_split(dataset.ratings)
    val = evaluation_set(split.val, split.train)
    rows, model, shown, relevant = _expected(dataset, split, val, tmp_path)
    return {
        "rows": rows,
        "expected": render_mmr_markdown(rows, 10, val),
        "model": model,
        "shown": shown,
        "relevant": relevant,
        "dataset": dataset,
        "split": split,
        "val": val,
    }


def _run(args, tmp_path, name="m"):
    return main(args, train_config=TINY, bpr_checkpoint_path=tmp_path / f"{name}_bpr.pt")


def test_prints_the_block_writes_the_checkpoint_and_the_figure(mmr_data, tmp_path, capsys):
    figure = tmp_path / "out" / "fig.png"
    assert _run(["--mmr", "--figure", str(figure)], tmp_path) == 0
    assert capsys.readouterr().out == mmr_data["expected"]
    assert load_model(tmp_path / "m_bpr.pt") is not None
    assert figure.read_bytes().startswith(PNG)
    assert [(n, lam) for n, lam, _ in mmr_data["rows"]] == [
        (n, lam) for n in ("genre", "embedding") for lam in SWEEP
    ]


def test_prints_the_mrr_column_with_the_independently_computed_value_in_every_row(
    mmr_data, tmp_path, capsys
):
    assert _run(["--mmr", "--figure", str(tmp_path / "f.png")], tmp_path) == 0
    cells = table_cells(capsys.readouterr().out)
    headers = [row for row in cells if row[0] == "lambda"]
    rows = [row for row in cells if row[0] not in ("lambda", "---:")]
    assert len(headers) == 2
    assert all(h[1:4] == ["Recall@10", "NDCG@10", "MRR@10"] for h in headers)
    assert len(rows) == len(mmr_data["shown"]) == 12
    values = []
    for row, recs in zip(rows, mmr_data["shown"], strict=True):
        expected = first_hit_mrr(recs, mmr_data["relevant"])
        values.append(expected)
        assert row[3] == f"{expected:.4f}"
        assert row[3] != row[2]
    assert len({round(v, 4) for v in values}) > 1  # the sweep moves MRR on this fixture


def test_lambda_one_is_the_plain_top_ten_of_the_bpr_model_for_both_similarities(mmr_data):
    d = mmr_data
    plain = model_recommendations(d["model"], d["val"].users, d["split"].train, d["dataset"])
    expected = evaluate(
        plain,
        relevant_by_user(d["val"].relevant),
        d["dataset"].genres,
        top_decile_items(d["split"].train, d["dataset"].n_items),
        d["dataset"].n_items,
        10,
    )
    at_one = [m for _, lam, m in d["rows"] if lam == 1.0]
    assert at_one == [expected, expected]
    genre = [m for n, _, m in d["rows"] if n == "genre"]
    assert genre[-1] != genre[0]  # the sweep changes something on this fixture


def test_write_uses_mmr_markers_keeps_other_blocks_and_is_idempotent(mmr_data, tmp_path):
    target = tmp_path / "notes" / "results.md"
    target.parent.mkdir()
    target.write_text(
        f"# T\n\n{RANK_BEGIN}\nRANK\n{RANK_END}\n\nmine\n\n{MMR_BEGIN}\nSTALE\n{MMR_END}\n\nend\n",
        encoding="utf-8",
    )
    figure = str(tmp_path / "f.png")
    assert _run(["--mmr", "--figure", figure, "--write", str(target)], tmp_path) == 0
    first = target.read_bytes()
    assert target.read_text(encoding="utf-8") == (
        f"# T\n\n{RANK_BEGIN}\nRANK\n{RANK_END}\n\nmine\n\n"
        f"{MMR_BEGIN}\n{mmr_data['expected']}{MMR_END}\n\nend\n"
    )
    _run(["--mmr", "--figure", figure, "--write", str(target)], tmp_path, "again")
    assert target.read_bytes() == first


def test_markers_are_the_documented_ones():
    assert MMR_BEGIN == "<!-- mmr:begin -->"
    assert MMR_END == "<!-- mmr:end -->"


@pytest.mark.parametrize("other", ["--split", "--baseline", "--train", "--rank"])
def test_mmr_is_mutually_exclusive_with_other_modes(other):
    with pytest.raises(SystemExit) as exc:
        main(["--mmr", other])
    assert exc.value.code == 2


def test_figure_without_mmr_is_rejected(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--rank", "--figure", "x.png"])
    assert exc.value.code == 2
    assert "--figure" in capsys.readouterr().err


def test_wiring_candidate_cut_off_final_length_sweep_catalogue_and_vectors(
    mmr_data, tmp_path, monkeypatch
):
    d = mmr_data
    calls = {"top": [], "rerank": [], "evaluate": [], "cosine": [], "train_bpr": []}
    for name, key in (
        ("top_k_masked", "top"),
        ("rerank_users", "rerank"),
        ("evaluate", "evaluate"),
        ("cosine_similarity", "cosine"),
        ("train_bpr", "train_bpr"),
    ):
        real = getattr(explore_module, name)

        def spy(*args, _real=real, _key=key, **kwargs):
            calls[_key].append(args)
            return _real(*args, **kwargs)

        monkeypatch.setattr(explore_module, name, spy)
    monkeypatch.setattr(
        explore_module, "train_mf", lambda *a: pytest.fail("--mmr must not train the MSE model")
    )
    _run(["--mmr", "--figure", str(tmp_path / "f.png")], tmp_path)

    assert len(calls["top"]) == 1
    scores, seen, candidate, k = calls["top"][0]
    assert k == 50
    assert scores.shape == (len(d["val"].users), d["dataset"].n_items)
    assert (candidate == warm_items(d["split"].train, d["dataset"].n_items)).all()
    all_seen = seen_matrix(d["split"].train, d["dataset"].n_users, d["dataset"].n_items)
    assert (seen == all_seen[d["val"].users]).all()

    assert [a[2:] for a in calls["rerank"]] == [(10, lam) for _ in range(2) for lam in SWEEP]
    assert all(set(a[0]) == {int(u) for u in d["val"].users} for a in calls["rerank"])
    assert len(calls["evaluate"]) == 12
    for args in calls["evaluate"]:
        assert args[4:] == (d["dataset"].n_items, 10)
        assert set(args[0]) == {int(u) for u in d["val"].users}
    assert len(calls["train_bpr"]) == 1
    train, val = calls["train_bpr"][0][:2]
    assert train.equals(d["split"].train) and val.equals(d["split"].val)
    assert len(d["split"].test) > 0
    vectors = calls["cosine"][0][0]
    assert vectors.shape == (d["dataset"].n_items, TINY.dim)
    assert np.array_equal(vectors, d["model"].item_emb.weight.detach().numpy())


def test_defaults_are_the_default_config_checkpoint_and_figure_path(mmr_data, monkeypatch):
    seen = {}
    dataset = load_dataset()

    def fake_train(train, val, n_users, n_items, config, path):
        seen["train"] = (config, path)

    def fake_load(path):
        return MatrixFactorization(dataset.n_users, dataset.n_items, 2, 3.0)

    def fake_save(figure, path):
        seen["figure"] = path

    monkeypatch.setattr(explore_module, "train_bpr", fake_train)
    monkeypatch.setattr(explore_module, "load_model", fake_load)
    monkeypatch.setattr(explore_module, "save_figure", fake_save)
    assert main(["--mmr"]) == 0
    assert seen["train"] == (TrainConfig(), checkpoint_dir() / "mf_bpr.pt")
    assert seen["figure"] == figure_path()


def test_figure_shows_the_computed_rows_with_diversity_on_x_and_recall_on_y(
    mmr_data, tmp_path, monkeypatch
):
    captured = []
    real = explore_module.save_figure

    def capture(figure, path):
        captured.append(figure)
        real(figure, path)

    monkeypatch.setattr(explore_module, "save_figure", capture)
    _run(["--mmr", "--figure", str(tmp_path / "f.png")], tmp_path)
    (fig,) = captured
    (axes,) = fig.axes
    for line, name in zip(axes.get_lines(), ("genre", "embedding"), strict=True):
        group = [m for n, _, m in mmr_data["rows"] if n == name]
        assert list(line.get_xdata()) == [m.diversity for m in group]
        assert list(line.get_ydata()) == [m.recall for m in group]
    assert axes.get_ylabel() == "Recall@10"
    assert len(axes.texts) == 12
    coverage = mmr_data["rows"][1][2].coverage
    assert axes.texts[1].get_text() == f"λ = 0.9, {100 * coverage:.1f}%"

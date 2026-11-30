import random

import pytest
from fixtures import write_movielens

from movie_recommender import explore as explore_module
from movie_recommender.baseline import recommend_popular
from movie_recommender.config import checkpoint_dir, data_dir
from movie_recommender.data import load_dataset
from movie_recommender.explore import (
    BASELINE_BEGIN,
    BASELINE_END,
    BEGIN,
    END,
    MF_BEGIN,
    MF_END,
    RANK_BEGIN,
    RANK_END,
    SPLIT_BEGIN,
    SPLIT_END,
    main,
    model_recommendations,
    splice_block,
)
from movie_recommender.metrics import (
    evaluate,
    relevant_by_user,
    render_ranking_markdown,
    render_results_markdown,
    top_decile_items,
)
from movie_recommender.model import MatrixFactorization
from movie_recommender.split import evaluation_set, render_split_markdown, time_split
from movie_recommender.stats import render_markdown, render_mf_markdown, summarize
from movie_recommender.train import (
    TrainConfig,
    TrainResult,
    load_model,
    train_bpr,
    train_mf,
)


@pytest.fixture
def block(tmp_path, monkeypatch):
    data = tmp_path / "ml"
    data.mkdir()
    write_movielens(data)
    monkeypatch.setenv("MOVIELENS_DIR", str(data))
    return render_markdown(summarize(load_dataset(data)))


def test_prints_block(block, capsys):
    assert main([]) == 0
    assert capsys.readouterr().out == block


def test_write_creates_file_with_markers(block, tmp_path, capsys):
    target = tmp_path / "notes" / "data.md"
    assert main(["--write", str(target)]) == 0
    assert target.read_text(encoding="utf-8") == f"{BEGIN}\n{block}{END}\n"
    assert b"\r\n" not in target.read_bytes()
    assert capsys.readouterr().out == block


def test_write_again_keeps_outside_text_and_replaces_block(block, tmp_path):
    target = tmp_path / "data.md"
    main(["--write", str(target)])
    target.write_text(
        f"# My title\n\nintro\n\n{BEGIN}\nSTALE\n{END}\n\nMy own paragraph.\n", encoding="utf-8"
    )
    main(["--write", str(target)])
    assert target.read_text(encoding="utf-8") == (
        f"# My title\n\nintro\n\n{BEGIN}\n{block}{END}\n\nMy own paragraph.\n"
    )


def test_write_is_idempotent(block, tmp_path):
    target = tmp_path / "data.md"
    main(["--write", str(target)])
    first = target.read_bytes()
    main(["--write", str(target)])
    assert target.read_bytes() == first


def test_file_without_markers_gets_block_appended():
    assert splice_block("# Title\n", "B\n") == f"# Title\n\n{BEGIN}\nB\n{END}\n"
    assert splice_block("# Title", "B\n") == f"# Title\n\n{BEGIN}\nB\n{END}\n"


@pytest.mark.parametrize(
    "text",
    [f"{BEGIN}\nonly begin\n", f"only end\n{END}\n", f"{END}\n{BEGIN}\n", f"{BEGIN}{BEGIN}{END}"],
)
def test_broken_markers_raise(text):
    with pytest.raises(ValueError, match="marker|comes before"):
        splice_block(text, "B\n")


@pytest.fixture
def split_block(tmp_path, monkeypatch):
    data = tmp_path / "ml"
    data.mkdir()
    items = [10, 20, 30, 40]
    ratings = [(1 + i % 5, items[i % 4], 1 + i % 3 + 2, 881250000 + i * 100) for i in range(20)]
    write_movielens(data, ratings=ratings)
    monkeypatch.setenv("MOVIELENS_DIR", str(data))
    s = time_split(load_dataset(data).ratings)
    return render_split_markdown(s, evaluation_set(s.val, s.train), evaluation_set(s.test, s.train))


def test_split_prints_split_block_not_data_block(split_block, capsys):
    assert main(["--split"]) == 0
    assert capsys.readouterr().out == split_block


def test_split_write_creates_file_with_split_markers(split_block, tmp_path):
    target = tmp_path / "notes" / "split.md"
    assert main(["--split", "--write", str(target)]) == 0
    text = target.read_text(encoding="utf-8")
    assert text == f"{SPLIT_BEGIN}\n{split_block}{SPLIT_END}\n"
    assert BEGIN not in text
    assert b"\r\n" not in target.read_bytes()


def test_split_write_again_keeps_outside_text_and_data_block(split_block, tmp_path):
    target = tmp_path / "both.md"
    target.write_text(
        f"# T\n\n{BEGIN}\nDATA\n{END}\n\nmine\n\n{SPLIT_BEGIN}\nSTALE\n{SPLIT_END}\n\nend\n",
        encoding="utf-8",
    )
    main(["--split", "--write", str(target)])
    assert target.read_text(encoding="utf-8") == (
        f"# T\n\n{BEGIN}\nDATA\n{END}\n\nmine\n\n{SPLIT_BEGIN}\n{split_block}{SPLIT_END}\n\nend\n"
    )


def test_data_write_writes_no_split_block(block, tmp_path):
    target = tmp_path / "data.md"
    main(["--write", str(target)])
    assert SPLIT_BEGIN not in target.read_text(encoding="utf-8")


def test_data_write_leaves_existing_split_block_alone(block, tmp_path):
    target = tmp_path / "both.md"
    target.write_text(f"{SPLIT_BEGIN}\nS\n{SPLIT_END}\n", encoding="utf-8")
    main(["--write", str(target)])
    text = target.read_text(encoding="utf-8")
    assert f"{SPLIT_BEGIN}\nS\n{SPLIT_END}\n" in text
    assert f"{BEGIN}\n{block}{END}\n" in text


def test_splice_block_with_other_markers():
    assert splice_block("x\n", "B\n", "<a>", "<b>") == "x\n\n<a>\nB\n<b>\n"


def test_split_write_replaces_block_in_file_with_only_split_markers(split_block, tmp_path):
    target = tmp_path / "only.md"
    target.write_text(f"{SPLIT_BEGIN}\nOLD\n{SPLIT_END}\n", encoding="utf-8")
    main(["--split", "--write", str(target)])
    assert target.read_text(encoding="utf-8") == f"{SPLIT_BEGIN}\n{split_block}{SPLIT_END}\n"


@pytest.mark.parametrize(
    "text",
    [f"{SPLIT_BEGIN}\nonly begin\n", f"{SPLIT_BEGIN}{SPLIT_BEGIN}{SPLIT_END}"],
)
def test_broken_split_markers_raise(text):
    with pytest.raises(ValueError, match="marker"):
        splice_block(text, "B\n", SPLIT_BEGIN, SPLIT_END)


def _rich_ratings():
    """31 items (30 and 31 unrated), 20 users, unequal counts. The most rated item in train
    is not the most rated overall (item 29 is rated by everyone, only in the late periods)."""
    rng = random.Random(7)
    rows = []
    for user in range(1, 21):
        for item in range(1, 29):
            if rng.random() < 0.45 - item * 0.012:  # lower ids are more popular
                rows.append((user, item, rng.randint(1, 5), rng.randint(0, 1000)))
    rows.sort(key=lambda r: r[3])
    last = rows[-1][3]
    rows = [(u, i, r, 881250000 + t) for u, i, r, t in rows]
    for user in range(1, 21):
        rows.append((user, 29, 4 + user % 2, 881250000 + last + 10 + user))
    return rows


@pytest.fixture
def baseline_block(tmp_path, monkeypatch):
    data = tmp_path / "ml"
    data.mkdir()
    items = [
        (i, f"Item {i} (1990)", "01-Jan-1990", [i % 5, 5 + i % 7, 12 + i % 3 * (i % 2)])
        for i in range(1, 32)
    ]
    write_movielens(data, ratings=_rich_ratings(), items=items)
    monkeypatch.setenv("MOVIELENS_DIR", str(data))
    dataset = load_dataset(data)
    s = time_split(dataset.ratings)
    val = evaluation_set(s.val, s.train)
    assert len(val.users) >= 2  # the fixture must score users
    recs = recommend_popular(s.train, val.users, 10, dataset.n_items)
    metrics = evaluate(
        recs,
        relevant_by_user(val.relevant),
        dataset.genres,
        top_decile_items(s.train, dataset.n_items),
        dataset.n_items,
        10,
    )
    return render_results_markdown(metrics, 10, val)


def test_baseline_prints_baseline_block(baseline_block, capsys):
    assert main(["--baseline"]) == 0
    assert capsys.readouterr().out == baseline_block


def first_hit_mrr(recs, relevant, k=10):
    """MRR@k by a plain loop over users, written apart from `metrics.mrr_at_k`."""
    total = 0.0
    for user, items in recs.items():
        for rank, item in enumerate(items[:k], start=1):
            if item in relevant[user]:
                total += 1 / rank
                break
    return total / len(recs)


def table_cells(text):
    """The cells of every `| ... |` line of a block, header first."""
    return [
        [cell.strip() for cell in line.strip("|").split("|")]
        for line in text.splitlines()
        if line.startswith("|")
    ]


def test_baseline_prints_the_mrr_column_with_the_independently_computed_value(
    baseline_block, capsys
):
    dataset = load_dataset(data_dir())
    split = time_split(dataset.ratings)
    val = evaluation_set(split.val, split.train)
    recs = recommend_popular(split.train, val.users, 10, dataset.n_items)
    expected = first_hit_mrr(recs, relevant_by_user(val.relevant))
    assert main(["--baseline"]) == 0
    header, _, row = table_cells(capsys.readouterr().out)
    assert header[1:4] == ["Recall@10", "NDCG@10", "MRR@10"]
    assert 0 < expected < 1  # the fixture scores users with and without a hit
    assert row[3] == f"{expected:.4f}"
    assert row[3] != row[2]  # not the NDCG cell


def test_baseline_write_creates_file_with_baseline_markers(baseline_block, tmp_path):
    target = tmp_path / "notes" / "results.md"
    assert main(["--baseline", "--write", str(target)]) == 0
    text = target.read_text(encoding="utf-8")
    assert text == f"{BASELINE_BEGIN}\n{baseline_block}{BASELINE_END}\n"
    assert BEGIN not in text
    assert SPLIT_BEGIN not in text
    assert b"\r\n" not in target.read_bytes()


def test_baseline_write_again_keeps_outside_text_and_other_blocks(baseline_block, tmp_path):
    target = tmp_path / "both.md"
    target.write_text(
        f"# T\n\n{BEGIN}\nDATA\n{END}\n\n{SPLIT_BEGIN}\nSPLIT\n{SPLIT_END}\n\nmine\n\n"
        f"{BASELINE_BEGIN}\nSTALE\n{BASELINE_END}\n\nend\n",
        encoding="utf-8",
    )
    main(["--baseline", "--write", str(target)])
    assert target.read_text(encoding="utf-8") == (
        f"# T\n\n{BEGIN}\nDATA\n{END}\n\n{SPLIT_BEGIN}\nSPLIT\n{SPLIT_END}\n\nmine\n\n"
        f"{BASELINE_BEGIN}\n{baseline_block}{BASELINE_END}\n\nend\n"
    )


def test_baseline_write_is_idempotent(baseline_block, tmp_path):
    target = tmp_path / "results.md"
    main(["--baseline", "--write", str(target)])
    first = target.read_bytes()
    main(["--baseline", "--write", str(target)])
    assert target.read_bytes() == first


def test_split_and_baseline_together_are_rejected(capsys):
    with pytest.raises(SystemExit) as raised:
        main(["--split", "--baseline"])
    assert raised.value.code == 2
    assert "not allowed with" in capsys.readouterr().err


# --- --train (the matrix-factorisation block) ---

TINY = TrainConfig(dim=2, lr=0.05, weight_decay=0.0, batch_size=8, max_epochs=2, patience=3)


@pytest.fixture
def mf_data(tmp_path, monkeypatch):
    data = tmp_path / "ml"
    data.mkdir()
    items = [10, 20, 30, 40]
    ratings = [(1 + i % 5, items[i % 4], 1 + i % 3 + 2, 881250000 + i * 100) for i in range(20)]
    write_movielens(data, ratings=ratings)
    monkeypatch.setenv("MOVIELENS_DIR", str(data))
    dataset = load_dataset(data)
    split = time_split(dataset.ratings)
    expected = render_mf_markdown(
        train_mf(
            split.train,
            split.val,
            dataset.n_users,
            dataset.n_items,
            TINY,
            tmp_path / "expected.pt",
        )
    )
    return expected, split


def test_train_prints_mf_block_and_writes_checkpoint(mf_data, tmp_path, capsys):
    expected, _ = mf_data
    ckpt = tmp_path / "ck" / "mf.pt"
    assert main(["--train"], train_config=TINY, checkpoint_path=ckpt) == 0
    assert capsys.readouterr().out == expected
    assert load_model(ckpt) is not None


def test_train_write_uses_mf_markers_and_is_idempotent(mf_data, tmp_path):
    expected, _ = mf_data
    target = tmp_path / "notes" / "results.md"
    ckpt = tmp_path / "mf.pt"
    assert main(["--train", "--write", str(target)], train_config=TINY, checkpoint_path=ckpt) == 0
    first = target.read_bytes()
    assert target.read_text(encoding="utf-8") == f"{MF_BEGIN}\n{expected}{MF_END}\n"
    assert b"\r\n" not in first
    main(["--train", "--write", str(target)], train_config=TINY, checkpoint_path=ckpt)
    assert target.read_bytes() == first


def test_train_write_keeps_outside_text_and_other_blocks(mf_data, tmp_path):
    expected, _ = mf_data
    target = tmp_path / "both.md"
    target.write_text(
        f"# T\n\n{BASELINE_BEGIN}\nBASE\n{BASELINE_END}\n\nmine\n\n"
        f"{MF_BEGIN}\nSTALE\n{MF_END}\n\n{SPLIT_BEGIN}\nSPLIT\n{SPLIT_END}\n\nend\n",
        encoding="utf-8",
    )
    main(["--train", "--write", str(target)], train_config=TINY, checkpoint_path=tmp_path / "m.pt")
    assert target.read_text(encoding="utf-8") == (
        f"# T\n\n{BASELINE_BEGIN}\nBASE\n{BASELINE_END}\n\nmine\n\n"
        f"{MF_BEGIN}\n{expected}{MF_END}\n\n{SPLIT_BEGIN}\nSPLIT\n{SPLIT_END}\n\nend\n"
    )


def test_train_gets_train_and_validation_frames_only(mf_data, tmp_path, monkeypatch):
    _, split = mf_data
    seen = {}
    real = explore_module.train_mf

    def spy(train, val, *args):
        seen["train"], seen["val"] = train, val
        return real(train, val, *args)

    monkeypatch.setattr(explore_module, "train_mf", spy)
    main(["--train"], train_config=TINY, checkpoint_path=tmp_path / "m.pt")
    assert seen["train"].equals(split.train) and seen["val"].equals(split.val)
    assert len(split.test) > 0


@pytest.mark.parametrize("other", ["--split", "--baseline"])
def test_train_is_mutually_exclusive_with_other_modes(other):
    with pytest.raises(SystemExit) as exc:
        main(["--train", other])
    assert exc.value.code == 2


def test_mf_markers_are_the_documented_ones():
    assert MF_BEGIN == "<!-- mf:begin -->"
    assert MF_END == "<!-- mf:end -->"


def test_train_defaults_are_the_default_config_and_checkpoint_path(mf_data, monkeypatch):
    seen = {}
    fixed = TrainResult(
        train_loss=[1.0, 0.5],
        val_rmse=[1.0, 0.9],
        best_epoch=2,
        baseline_rmse=1.1,
        n_val_rows=2,
        n_train_rows=16,
        stopped_early=False,
    )

    def spy(train, val, n_users, n_items, config, path):
        seen["config"], seen["path"] = config, path
        return fixed

    monkeypatch.setattr(explore_module, "train_mf", spy)
    assert main(["--train"]) == 0
    assert seen["config"] == TrainConfig()
    assert seen["path"] == checkpoint_dir() / "mf.pt"


# --- --rank (the ranking comparison block) ---


def _rank_expected(dataset, split, val, config, tmp_path):
    """The block built independently of `rank_block`, from the same public pieces."""
    train_mf(split.train, split.val, dataset.n_users, dataset.n_items, config, tmp_path / "e1.pt")
    train_bpr(split.train, split.val, dataset.n_users, dataset.n_items, config, tmp_path / "e2.pt")
    popular = top_decile_items(split.train, dataset.n_items)
    relevant = relevant_by_user(val.relevant)
    rows = {}
    for name, rec in {
        "popularity": recommend_popular(split.train, val.users, 10, dataset.n_items),
        "MF (MSE)": model_recommendations(
            load_model(tmp_path / "e1.pt"), val.users, split.train, dataset
        ),
        "MF (BPR)": model_recommendations(
            load_model(tmp_path / "e2.pt"), val.users, split.train, dataset
        ),
    }.items():
        rows[name] = evaluate(rec, relevant, dataset.genres, popular, dataset.n_items, 10)
    return render_ranking_markdown(rows, 10, val), rows


@pytest.fixture
def rank_data(tmp_path, monkeypatch):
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
    assert len(val.users) >= 2
    expected, rows = _rank_expected(dataset, split, val, TINY, tmp_path)
    return expected, rows, baseline_row(dataset, split, val)


def baseline_row(dataset, split, val):
    recs = recommend_popular(split.train, val.users, 10, dataset.n_items)
    return evaluate(
        recs,
        relevant_by_user(val.relevant),
        dataset.genres,
        top_decile_items(split.train, dataset.n_items),
        dataset.n_items,
        10,
    )


def _run_rank(args, tmp_path, name="r"):
    return main(
        args,
        train_config=TINY,
        checkpoint_path=tmp_path / f"{name}_mse.pt",
        bpr_checkpoint_path=tmp_path / f"{name}_bpr.pt",
    )


def test_rank_prints_the_block_and_writes_both_checkpoints(rank_data, tmp_path, capsys):
    expected, rows, _ = rank_data
    assert _run_rank(["--rank"], tmp_path) == 0
    assert capsys.readouterr().out == expected
    assert load_model(tmp_path / "r_mse.pt") is not None
    assert load_model(tmp_path / "r_bpr.pt") is not None
    assert list(rows) == ["popularity", "MF (MSE)", "MF (BPR)"]
    assert expected.count("\n| ") >= 3


def test_rank_prints_the_mrr_column_with_the_independently_computed_values(
    rank_data, tmp_path, capsys
):
    assert _run_rank(["--rank"], tmp_path) == 0
    header, _, *rows = table_cells(capsys.readouterr().out)
    assert header[1:4] == ["Recall@10", "NDCG@10", "MRR@10"]
    dataset = load_dataset(data_dir())
    split = time_split(dataset.ratings)
    val = evaluation_set(split.val, split.train)
    relevant = relevant_by_user(val.relevant)
    recs = {
        "popularity": recommend_popular(split.train, val.users, 10, dataset.n_items),
        "MF (MSE)": model_recommendations(
            load_model(tmp_path / "r_mse.pt"), val.users, split.train, dataset
        ),
        "MF (BPR)": model_recommendations(
            load_model(tmp_path / "r_bpr.pt"), val.users, split.train, dataset
        ),
    }
    assert [row[0] for row in rows] == list(recs)
    for row in rows:
        assert row[3] == f"{first_hit_mrr(recs[row[0]], relevant):.4f}"
        assert row[3] != row[2]
    assert len({row[3] for row in rows}) == 3  # the three rows differ on MRR


def test_rank_popularity_row_is_the_baseline_row(rank_data):
    _, rows, baseline = rank_data
    assert rows["popularity"] == baseline
    assert rows["MF (MSE)"].n_users == rows["MF (BPR)"].n_users == baseline.n_users


def test_rank_write_uses_rank_markers_keeps_other_blocks_and_is_idempotent(rank_data, tmp_path):
    expected, _, _ = rank_data
    target = tmp_path / "notes" / "results.md"
    target.parent.mkdir()
    other = (
        f"# T\n\n{BASELINE_BEGIN}\nBASE\n{BASELINE_END}\n\nmine\n\n"
        f"{MF_BEGIN}\nMF\n{MF_END}\n\n{RANK_BEGIN}\nSTALE\n{RANK_END}\n\nend\n"
    )
    target.write_text(other, encoding="utf-8")
    assert _run_rank(["--rank", "--write", str(target)], tmp_path) == 0
    first = target.read_bytes()
    assert target.read_text(encoding="utf-8") == (
        f"# T\n\n{BASELINE_BEGIN}\nBASE\n{BASELINE_END}\n\nmine\n\n"
        f"{MF_BEGIN}\nMF\n{MF_END}\n\n{RANK_BEGIN}\n{expected}{RANK_END}\n\nend\n"
    )
    assert b"\r\n" not in first
    _run_rank(["--rank", "--write", str(target)], tmp_path, "again")
    assert target.read_bytes() == first


def test_rank_markers_are_the_documented_ones():
    assert RANK_BEGIN == "<!-- rank:begin -->"
    assert RANK_END == "<!-- rank:end -->"


@pytest.mark.parametrize("other", ["--split", "--baseline", "--train"])
def test_rank_is_mutually_exclusive_with_other_modes(other):
    with pytest.raises(SystemExit) as exc:
        main(["--rank", other])
    assert exc.value.code == 2


def test_rank_trains_on_train_and_validation_frames_only(rank_data, tmp_path, monkeypatch):
    seen = []
    for name in ("train_mf", "train_bpr"):
        real = getattr(explore_module, name)

        def spy(train, val, *args, _real=real):
            seen.append((train, val))
            return _real(train, val, *args)

        monkeypatch.setattr(explore_module, name, spy)
    _run_rank(["--rank"], tmp_path)
    split = time_split(load_dataset().ratings)
    assert len(seen) == 2
    for train, val in seen:
        assert train.equals(split.train) and val.equals(split.val)
    assert len(split.test) > 0


def test_rank_defaults_are_the_default_config_and_checkpoint_paths(rank_data, monkeypatch):
    seen = []
    dataset = load_dataset()

    def fake_train(train, val, n_users, n_items, config, path):
        seen.append((config, path))  # nothing is trained or written

    def fake_load(path):
        return MatrixFactorization(dataset.n_users, dataset.n_items, 2, 3.0)

    monkeypatch.setattr(explore_module, "train_mf", fake_train)
    monkeypatch.setattr(explore_module, "train_bpr", fake_train)
    monkeypatch.setattr(explore_module, "load_model", fake_load)
    assert main(["--rank"]) == 0
    assert seen == [
        (TrainConfig(), checkpoint_dir() / "mf.pt"),
        (TrainConfig(), checkpoint_dir() / "mf_bpr.pt"),
    ]


def test_model_recommendations_return_k_items_per_user(rank_data):
    dataset = load_dataset()
    split, val = explore_module.split_and_val(dataset.ratings)
    model = MatrixFactorization(dataset.n_users, dataset.n_items, 2, 3.0)
    rec = model_recommendations(model, val.users, split.train, dataset)
    assert set(rec) == {int(u) for u in val.users}
    assert all(len(items) == 10 for items in rec.values())


def test_rank_gets_the_popularity_inputs_of_the_baseline(rank_data, tmp_path, monkeypatch):
    seen = []
    real = explore_module.recommend_popular

    def spy(*args):
        seen.append(args)
        return real(*args)

    monkeypatch.setattr(explore_module, "recommend_popular", spy)
    _run_rank(["--rank"], tmp_path)
    dataset = load_dataset()
    split, val = explore_module.split_and_val(dataset.ratings)
    assert len(seen) == 1
    train, users, k, n_items = seen[0]
    assert train.equals(split.train) and (users == val.users).all()
    assert (k, n_items) == (10, dataset.n_items)

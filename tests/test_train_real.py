import dataclasses
from pathlib import Path

import pytest
import torch

from movie_recommender.data import load_dataset
from movie_recommender.explore import MF_BEGIN, MF_END, mf_block
from movie_recommender.split import evaluation_set, time_split
from movie_recommender.train import TrainConfig, load_model, train_mf

NOTES = Path(__file__).resolve().parents[1] / "notes" / "results.md"
FEW_EPOCHS = dataclasses.replace(TrainConfig(), max_epochs=5)


@pytest.fixture(scope="module")
def dataset():
    return load_dataset()


@pytest.fixture(scope="module")
def run(dataset, tmp_path_factory):
    split = time_split(dataset.ratings)
    path = tmp_path_factory.mktemp("ckpt") / "mf.pt"
    result = train_mf(split.train, split.val, dataset.n_users, dataset.n_items, FEW_EPOCHS, path)
    return split, result, path


@pytest.mark.needs_data
def test_warm_validation_rows_equal_the_split_count(run):
    split, result, _ = run
    ev = evaluation_set(split.val, split.train)
    assert result.n_val_rows == ev.n_ratings - ev.n_ratings_cold
    assert result.n_train_rows == len(split.train)


@pytest.mark.needs_data
def test_real_loss_falls_and_beats_the_global_mean(run):
    _, result, _ = run
    assert result.train_loss[-1] < result.train_loss[0]
    assert min(result.val_rmse) < result.baseline_rmse


@pytest.mark.needs_data
def test_real_checkpoint_reloads_with_identical_predictions(run, dataset, tmp_path):
    split, result, path = run
    first, second = load_model(path), load_model(path)
    users = torch.tensor(split.val["user_idx"].to_numpy()[:200])
    items = torch.tensor(split.val["item_idx"].to_numpy()[:200])
    assert torch.equal(first(users, items), second(users, items))
    again = tmp_path / "again.pt"
    train_mf(split.train, split.val, dataset.n_users, dataset.n_items, FEW_EPOCHS, again)
    assert torch.equal(load_model(again)(users, items), first(users, items))


@pytest.mark.needs_data
def test_committed_block_equals_a_fresh_full_run(dataset, tmp_path):
    text = NOTES.read_text(encoding="utf-8")
    committed = text.split(MF_BEGIN + "\n", 1)[1].split(MF_END, 1)[0]
    assert mf_block(dataset, TrainConfig(), tmp_path / "mf.pt") == committed

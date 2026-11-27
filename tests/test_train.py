import dataclasses
import pickle

import numpy as np
import pandas as pd
import pytest
import torch

from movie_recommender import train as train_module
from movie_recommender.model import MatrixFactorization
from movie_recommender.train import (
    TrainConfig,
    TrainResult,
    load_model,
    ratings_dataset,
    save_checkpoint,
    train_mf,
)

N_USERS, N_ITEMS = 30, 20


def _frame(users, items, ratings):
    return pd.DataFrame(
        {
            "user_idx": np.asarray(users, dtype=np.int64),
            "item_idx": np.asarray(items, dtype=np.int64),
            "rating": np.asarray(ratings, dtype=np.int64),
            "timestamp": np.zeros(len(users), dtype=np.int64),
        }
    )


def low_rank(noise=0.0, n_train=400, seed=1):
    """Ratings from a seeded rank-2 matrix: (train, val) over 30 users x 20 items."""
    rng = np.random.default_rng(seed)
    u, v = rng.normal(size=(N_USERS, 2)), rng.normal(size=(N_ITEMS, 2))
    grid = np.array([(a, b) for a in range(N_USERS) for b in range(N_ITEMS)])
    grid = grid[rng.permutation(len(grid))]
    raw = 3.0 + (u[grid[:, 0]] * v[grid[:, 1]]).sum(1) * 1.2 + rng.normal(0, noise, len(grid))
    rated = _frame(grid[:, 0], grid[:, 1], np.clip(np.round(raw), 1, 5))
    train, val = rated.iloc[:n_train], rated.iloc[n_train:]
    return train.reset_index(drop=True), val.reset_index(drop=True)


FAST = TrainConfig(dim=4, lr=0.02, weight_decay=0.0, batch_size=64, max_epochs=25, patience=3)


def seeded_model_mse(train, dim, seed):
    """MSE of the freshly seeded model on all training rows (the first epoch's loss)."""
    torch.manual_seed(seed)
    model = MatrixFactorization(N_USERS, N_ITEMS, dim, float(train.rating.mean()))
    users, items, ratings = ratings_dataset(train).tensors
    return torch.mean((model(users, items) - ratings) ** 2).item()


def test_defaults_are_the_spec_values():
    c = TrainConfig()
    assert (c.dim, c.lr, c.weight_decay, c.batch_size) == (32, 0.005, 0.01, 1024)
    assert (c.max_epochs, c.patience, c.seed) == (50, 3, 0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        c.dim = 1


# --- AC4 ---


def test_ratings_dataset_rows():
    ds = ratings_dataset(_frame([5, 0, 7], [2, 9, 1], [4, 1, 5]))
    assert len(ds) == 3
    for i, expected in enumerate([(5, 2, 4.0), (0, 9, 1.0), (7, 1, 5.0)]):
        user, item, rating = ds[i]
        assert (user.item(), item.item(), rating.item()) == expected
        assert user.dtype == torch.int64 and item.dtype == torch.int64
        assert rating.dtype == torch.float32


def test_ratings_dataset_empty():
    assert len(ratings_dataset(_frame([], [], []))) == 0


# --- AC11 ---


def test_checkpoint_round_trip_is_exact(tmp_path):
    torch.manual_seed(3)
    model = MatrixFactorization(6, 5, dim=3, global_mean=3.7).eval()
    path = tmp_path / "sub" / "mf.pt"
    save_checkpoint(path, model, 6, 5, 3)
    loaded = load_model(path)
    users, items = torch.tensor([0, 5, 2, 3]), torch.tensor([4, 0, 1, 2])
    assert not loaded.training
    assert torch.equal(loaded(users, items), model(users, items))
    assert float(loaded.global_mean) == pytest.approx(3.7)
    ckpt = torch.load(path, weights_only=True)
    assert set(ckpt) == {"state_dict", "n_users", "n_items", "dim"}
    assert (ckpt["n_users"], ckpt["n_items"], ckpt["dim"]) == (6, 5, 3)


class _Evil:
    def __reduce__(self):
        return (print, ("pwned",))


def test_load_refuses_pickled_objects(tmp_path):
    path = tmp_path / "bad.pt"
    torch.save({"state_dict": {}, "n_users": 1, "n_items": 1, "dim": 1, "extra": _Evil()}, path)
    with pytest.raises(pickle.UnpicklingError):
        load_model(path)


# --- AC5, AC7 ---


def test_loss_falls_and_beats_baseline(tmp_path):
    train, val = low_rank()
    result = train_mf(train, val, N_USERS, N_ITEMS, FAST, tmp_path / "mf.pt")
    assert isinstance(result, TrainResult)
    assert len(result.train_loss) == len(result.val_rmse)
    assert result.train_loss[-1] < result.train_loss[0]
    assert min(result.val_rmse) < result.baseline_rmse
    assert result.n_train_rows == 400 and result.n_val_rows == len(val)
    assert (tmp_path / "mf.pt").is_file()


def test_first_epoch_loss_is_mse_of_seeded_model_on_one_batch(tmp_path):
    train, val = low_rank()
    config = dataclasses.replace(FAST, batch_size=10_000, max_epochs=1, seed=5)
    result = train_mf(train, val, N_USERS, N_ITEMS, config, tmp_path / "mf.pt")
    assert result.train_loss[0] == pytest.approx(seeded_model_mse(train, 4, 5), rel=1e-5)


def test_epoch_loss_weights_batches_by_size(tmp_path):
    # 10 rows with batch_size 4: batches of 4, 4, 2. lr = 0 keeps the model fixed, so the
    # epoch loss must equal the per-row mean however the batches fall.
    train, val = low_rank(n_train=10)
    val = val[val.user_idx.isin(train.user_idx) & val.item_idx.isin(train.item_idx)]
    config = dataclasses.replace(FAST, batch_size=4, lr=0.0, max_epochs=1, seed=2)
    result = train_mf(train, val, N_USERS, N_ITEMS, config, tmp_path / "mf.pt")
    assert result.train_loss[0] == pytest.approx(seeded_model_mse(train, 4, 2), rel=1e-5)


def test_global_mean_is_train_only(tmp_path):
    train = _frame([0, 1, 0, 1], [0, 0, 1, 1], [1, 1, 1, 1])  # mean 1
    val = _frame([0, 1], [0, 1], [5, 5])  # train + val mean would be 2.33
    config = dataclasses.replace(FAST, max_epochs=1, lr=0.0)
    result = train_mf(train, val, 2, 2, config, tmp_path / "mf.pt")
    assert float(load_model(tmp_path / "mf.pt").global_mean) == pytest.approx(1.0)
    assert result.baseline_rmse == pytest.approx(4.0)


# --- AC8 ---


def test_cold_validation_rows_are_ignored(tmp_path):
    train, val = low_rank()
    cold = _frame([N_USERS, 0], [0, N_ITEMS], [1, 1])  # a cold user, then a cold item
    with_cold = pd.concat([val, cold], ignore_index=True)
    config = dataclasses.replace(FAST, max_epochs=3)
    a = train_mf(train, val, N_USERS + 1, N_ITEMS + 1, config, tmp_path / "a.pt")
    b = train_mf(train, with_cold, N_USERS + 1, N_ITEMS + 1, config, tmp_path / "b.pt")
    assert b.n_val_rows == a.n_val_rows == len(val)
    assert b.val_rmse == a.val_rmse
    assert b.baseline_rmse == a.baseline_rmse


def test_validation_runs_in_eval_mode_without_grad(tmp_path, monkeypatch):
    calls = []
    original = MatrixFactorization.forward

    def spy(self, users, items):
        calls.append((self.training, torch.is_grad_enabled()))
        return original(self, users, items)

    monkeypatch.setattr(MatrixFactorization, "forward", spy)
    train, val = low_rank()
    config = dataclasses.replace(FAST, batch_size=10_000, max_epochs=2, patience=5)
    train_mf(train, val, N_USERS, N_ITEMS, config, tmp_path / "mf.pt")
    assert calls == [(True, True), (False, False)] * 2


# --- AC9 ---


def noisy_run(tmp_path, name="mf.pt", **changes):
    train, val = low_rank(noise=1.5, n_train=120)
    config = TrainConfig(dim=8, lr=0.05, weight_decay=0.0, batch_size=32, max_epochs=200)
    path = tmp_path / name
    config = dataclasses.replace(config, **changes)
    return train_mf(train, val, N_USERS, N_ITEMS, config, path), path


def test_stops_exactly_patience_epochs_after_the_best(tmp_path):
    result, _ = noisy_run(tmp_path)
    assert result.stopped_early
    assert len(result.val_rmse) == result.best_epoch + 3
    best = result.val_rmse[result.best_epoch - 1]
    assert best == min(result.val_rmse)
    assert all(v >= best for v in result.val_rmse[result.best_epoch :])
    assert len(result.val_rmse) < 200


def test_patience_is_respected(tmp_path):
    result, _ = noisy_run(tmp_path, patience=1)
    assert len(result.val_rmse) == result.best_epoch + 1


def test_a_tie_is_not_an_improvement(tmp_path):
    train, val = low_rank()
    config = dataclasses.replace(FAST, lr=0.0, patience=2, max_epochs=20)
    result = train_mf(train, val, N_USERS, N_ITEMS, config, tmp_path / "mf.pt")
    assert len(set(result.val_rmse)) == 1
    assert result.best_epoch == 1
    assert len(result.val_rmse) == 3
    assert result.stopped_early


def test_runs_to_max_epochs_without_stopping(tmp_path):
    train, val = low_rank()
    config = dataclasses.replace(FAST, max_epochs=2, patience=10)
    result = train_mf(train, val, N_USERS, N_ITEMS, config, tmp_path / "mf.pt")
    assert len(result.val_rmse) == 2
    assert not result.stopped_early


def test_checkpoint_is_the_best_epoch_not_the_last(tmp_path, monkeypatch):
    saved = []
    original = train_module.save_checkpoint

    def spy(*args):
        saved.append(args[1].state_dict()["user_emb.weight"].clone())
        original(*args)

    monkeypatch.setattr(train_module, "save_checkpoint", spy)
    full, full_path = noisy_run(tmp_path, "full.pt")
    improvements = [
        i for i, v in enumerate(full.val_rmse) if v < min(full.val_rmse[:i], default=float("inf"))
    ]
    assert len(full.val_rmse) > full.best_epoch
    assert len(saved) == len(improvements)  # saved on each improvement only
    assert improvements[-1] == full.best_epoch - 1
    on_disk = load_model(full_path).user_emb.weight
    assert torch.equal(on_disk, saved[-1])
    # the best epoch's weights, as a run that stops at that epoch leaves them
    _, upto_path = noisy_run(tmp_path, "upto.pt", max_epochs=full.best_epoch, patience=99)
    assert torch.equal(load_model(upto_path).user_emb.weight, on_disk)


# --- AC6 ---


def test_same_seed_same_curves_different_seed_differs(tmp_path):
    train, val = low_rank()
    config = dataclasses.replace(FAST, max_epochs=4, patience=9)
    other = dataclasses.replace(config, seed=1)
    a = train_mf(train, val, N_USERS, N_ITEMS, config, tmp_path / "a.pt")
    b = train_mf(train, val, N_USERS, N_ITEMS, config, tmp_path / "b.pt")
    c = train_mf(train, val, N_USERS, N_ITEMS, other, tmp_path / "c.pt")
    assert a.train_loss == b.train_loss and a.val_rmse == b.val_rmse
    assert c.train_loss[0] != a.train_loss[0]


# --- AC10 ---


def test_empty_train_raises(tmp_path):
    _, val = low_rank()
    with pytest.raises(ValueError, match="train has no rows"):
        train_mf(_frame([], [], []), val, N_USERS, N_ITEMS, FAST, tmp_path / "mf.pt")


def test_no_warm_validation_rows_raises(tmp_path):
    train, _ = low_rank()
    with pytest.raises(ValueError, match="validation"):
        train_mf(train, _frame([], [], []), N_USERS, N_ITEMS, FAST, tmp_path / "mf.pt")
    cold = _frame([N_USERS], [0], [3])
    with pytest.raises(ValueError, match="validation"):
        train_mf(train, cold, N_USERS + 1, N_ITEMS, FAST, tmp_path / "mf.pt")
    assert not (tmp_path / "mf.pt").exists()


# --- the validation metric, the loader and the optimiser are built as specified ---


def test_val_rmse_is_the_root_of_the_mean_squared_error(tmp_path):
    train, val = low_rank()
    config = dataclasses.replace(FAST, lr=0.0, max_epochs=1, seed=4)
    result = train_mf(train, val, N_USERS, N_ITEMS, config, tmp_path / "mf.pt")
    torch.manual_seed(4)
    model = MatrixFactorization(N_USERS, N_ITEMS, 4, float(train.rating.mean()))
    users, items, ratings = ratings_dataset(val).tensors
    mse = torch.mean((model(users, items) - ratings) ** 2).item()
    assert result.val_rmse[0] == pytest.approx(mse**0.5, rel=1e-5)
    assert result.val_rmse[0] != pytest.approx(mse, rel=1e-3)


def test_loader_and_optimiser_are_built_as_specified(tmp_path, monkeypatch):
    loaders, optimisers = [], []
    real_loader, real_adamw = train_module.DataLoader, torch.optim.AdamW

    def loader_spy(*args, **kwargs):
        loaders.append(kwargs)
        return real_loader(*args, **kwargs)

    def adamw_spy(*args, **kwargs):
        optimisers.append(kwargs)
        return real_adamw(*args, **kwargs)

    monkeypatch.setattr(train_module, "DataLoader", loader_spy)
    monkeypatch.setattr(torch.optim, "AdamW", adamw_spy)
    train, val = low_rank()
    config = dataclasses.replace(FAST, seed=7, weight_decay=0.03, max_epochs=1)
    train_mf(train, val, N_USERS, N_ITEMS, config, tmp_path / "mf.pt")
    (kwargs,) = loaders
    assert kwargs["shuffle"] is True
    assert kwargs["num_workers"] == 0
    assert kwargs["batch_size"] == config.batch_size
    assert kwargs["generator"].initial_seed() == 7
    assert optimisers == [{"lr": config.lr, "weight_decay": 0.03}]

"""Train the matrix-factorisation model (MSE or BPR) and write its checkpoint (I/O layer).

Takes frames with the `Dataset.ratings` columns (`user_idx`, `item_idx`,
`rating`); it never imports `data`, so a caller wires it.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from pandas import DataFrame
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from movie_recommender.model import MatrixFactorization
from movie_recommender.ranking import (
    positive_pairs,
    sample_negatives,
    seen_matrix,
    warm_rows,
)
from movie_recommender.split import RELEVANT_MIN_RATING


@dataclass(frozen=True)
class TrainConfig:
    dim: int = 32
    lr: float = 0.005
    weight_decay: float = 0.01
    batch_size: int = 1024
    max_epochs: int = 50
    patience: int = 3
    seed: int = 0


@dataclass(frozen=True)
class TrainResult:
    train_loss: list[float]  # one per epoch run
    val_rmse: list[float]  # one per epoch run, warm validation rows only
    best_epoch: int  # 1-based
    baseline_rmse: float  # the train mean as the prediction, same rows
    n_val_rows: int
    n_train_rows: int
    stopped_early: bool


def ratings_dataset(frame: DataFrame) -> TensorDataset:
    """(user_idx, item_idx, rating) as int64, int64, float32; item i is row i."""
    return TensorDataset(
        torch.tensor(frame["user_idx"].to_numpy(dtype=np.int64)),
        torch.tensor(frame["item_idx"].to_numpy(dtype=np.int64)),
        torch.tensor(frame["rating"].to_numpy(dtype=np.float32)),
    )


def save_checkpoint(path: Path, model: nn.Module, n_users: int, n_items: int, dim: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {"state_dict": model.state_dict(), "n_users": n_users, "n_items": n_items, "dim": dim},
        path,
    )


def load_model(path: Path) -> MatrixFactorization:
    # weights_only=True: a checkpoint is tensors and ints, and must not run code on load.
    ckpt = torch.load(path, weights_only=True)
    model = MatrixFactorization(ckpt["n_users"], ckpt["n_items"], ckpt["dim"])
    model.load_state_dict(ckpt["state_dict"])
    return model.eval()


def train_mf(
    train: DataFrame,
    val: DataFrame,
    n_users: int,
    n_items: int,
    config: TrainConfig,
    checkpoint_path: Path,
) -> TrainResult:
    """Train with early stopping; the best epoch's weights end up at `checkpoint_path`."""
    if len(train) == 0:
        raise ValueError("train has no rows")
    warm = warm_rows(val, train)  # I1: the cold rule lives in `ranking`
    if len(warm) == 0:
        raise ValueError("validation has no rows with a user and an item seen in train")

    torch.manual_seed(config.seed)
    global_mean = float(train["rating"].mean())  # train only, never validation
    model = MatrixFactorization(n_users, n_items, config.dim, global_mean)
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=config.lr, weight_decay=config.weight_decay
    )
    loss_fn = nn.MSELoss()
    loader = DataLoader(
        ratings_dataset(train),
        batch_size=config.batch_size,
        shuffle=True,
        num_workers=0,
        generator=torch.Generator().manual_seed(config.seed),
    )
    val_users, val_items, val_ratings = ratings_dataset(warm).tensors
    baseline_rmse = float(np.sqrt(((warm["rating"].to_numpy() - global_mean) ** 2).mean()))

    train_loss: list[float] = []
    val_rmse: list[float] = []
    best_rmse = float("inf")
    best_epoch = 0
    stopped_early = False
    for epoch in range(1, config.max_epochs + 1):
        model.train()
        total = 0.0
        for users, items, ratings in loader:
            optimizer.zero_grad()
            loss = loss_fn(model(users, items), ratings)
            loss.backward()
            optimizer.step()
            total += loss.item() * len(ratings)  # weight by batch size: the last may be smaller
        train_loss.append(total / len(train))

        model.eval()
        with torch.no_grad():
            rmse = torch.sqrt(loss_fn(model(val_users, val_items), val_ratings)).item()
        val_rmse.append(rmse)

        if rmse < best_rmse:  # strict: a tie is no improvement
            best_rmse, best_epoch = rmse, epoch
            save_checkpoint(checkpoint_path, model, n_users, n_items, config.dim)
        elif epoch - best_epoch >= config.patience:
            stopped_early = True
            break

    return TrainResult(
        train_loss=train_loss,
        val_rmse=val_rmse,
        best_epoch=best_epoch,
        baseline_rmse=baseline_rmse,
        n_val_rows=len(warm),
        n_train_rows=len(train),
        stopped_early=stopped_early,
    )


@dataclass(frozen=True)
class BprResult:
    train_loss: list[float]  # one per epoch run
    val_loss: list[float]  # one per epoch run, on the fixed validation pairs
    best_epoch: int  # 1-based
    n_train_pairs: int
    n_val_pairs: int
    stopped_early: bool


def bpr_loss(pos_scores: torch.Tensor, neg_scores: torch.Tensor) -> torch.Tensor:
    """`-log(sigmoid(pos - neg))` averaged; `logsigmoid` stays finite for large differences."""
    return -F.logsigmoid(pos_scores - neg_scores).mean()


def train_bpr(
    train: DataFrame,
    val: DataFrame,
    n_users: int,
    n_items: int,
    config: TrainConfig,
    checkpoint_path: Path,
) -> BprResult:
    """Train with the BPR loss on implicit feedback; the best epoch ends up at `checkpoint_path`.

    Positives are the train rows rated `RELEVANT_MIN_RATING` or more; each epoch pairs them
    with fresh negatives (items the user has not rated in train, seeded by `seed + epoch`).
    I3: early stopping watches the BPR loss on the warm validation positives, each with one
    negative drawn once (seed `seed`) and kept fixed, so the epochs are comparable.
    """
    users, positives = positive_pairs(train)
    if len(users) == 0:
        raise ValueError(f"train has no positive rows (rating >= {RELEVANT_MIN_RATING})")
    warm = warm_rows(val, train)
    warm = warm[warm["rating"] >= RELEVANT_MIN_RATING]
    if len(warm) == 0:
        raise ValueError("validation has no positive rows with a user and an item seen in train")

    torch.manual_seed(config.seed)
    model = MatrixFactorization(n_users, n_items, config.dim, float(train["rating"].mean()))
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=config.lr, weight_decay=config.weight_decay
    )
    rated = seen_matrix(train, n_users, n_items)  # any train rating: never a negative
    generator = torch.Generator().manual_seed(config.seed)
    train_users, train_pos = torch.tensor(users), torch.tensor(positives)
    val_users = torch.tensor(warm["user_idx"].to_numpy(dtype=np.int64))
    val_pos = torch.tensor(warm["item_idx"].to_numpy(dtype=np.int64))
    val_neg = torch.tensor(
        sample_negatives(val_users.numpy(), rated, np.random.default_rng(config.seed))
    )

    train_loss: list[float] = []
    val_loss: list[float] = []
    best_loss = float("inf")
    best_epoch = 0
    stopped_early = False
    for epoch in range(1, config.max_epochs + 1):
        negatives = sample_negatives(users, rated, np.random.default_rng(config.seed + epoch))
        loader = DataLoader(
            TensorDataset(train_users, train_pos, torch.tensor(negatives)),
            batch_size=config.batch_size,
            shuffle=True,
            num_workers=0,
            generator=generator,
        )
        model.train()
        total = 0.0
        for batch_users, batch_pos, batch_neg in loader:
            optimizer.zero_grad()
            loss = bpr_loss(model(batch_users, batch_pos), model(batch_users, batch_neg))
            loss.backward()
            optimizer.step()
            total += loss.item() * len(batch_users)  # weight by batch size: the last may be smaller
        train_loss.append(total / len(users))

        model.eval()
        with torch.no_grad():
            current = bpr_loss(model(val_users, val_pos), model(val_users, val_neg)).item()
        val_loss.append(current)

        if current < best_loss:  # strict: a tie is no improvement
            best_loss, best_epoch = current, epoch
            save_checkpoint(checkpoint_path, model, n_users, n_items, config.dim)
        elif epoch - best_epoch >= config.patience:
            stopped_early = True
            break

    return BprResult(
        train_loss=train_loss,
        val_loss=val_loss,
        best_epoch=best_epoch,
        n_train_pairs=len(users),
        n_val_pairs=len(warm),
        stopped_early=stopped_early,
    )

"""Matrix-factorisation rating model (pure core): tensors in, tensors out."""

import torch
from torch import nn


class MatrixFactorization(nn.Module):
    """Predicts a rating as `global_mean + user_bias + item_bias + user_vec . item_vec`."""

    def __init__(self, n_users: int, n_items: int, dim: int = 32, global_mean: float = 0.0):
        super().__init__()
        self.user_emb = nn.Embedding(n_users, dim)
        self.item_emb = nn.Embedding(n_items, dim)
        self.user_bias = nn.Embedding(n_users, 1)
        self.item_bias = nn.Embedding(n_items, 1)
        nn.init.normal_(self.user_emb.weight, mean=0.0, std=0.1)
        nn.init.normal_(self.item_emb.weight, mean=0.0, std=0.1)
        nn.init.zeros_(self.user_bias.weight)
        nn.init.zeros_(self.item_bias.weight)
        # A buffer, not a parameter: saved in the state_dict, never trained.
        self.register_buffer("global_mean", torch.tensor(float(global_mean), dtype=torch.float32))

    def forward(self, users: torch.Tensor, items: torch.Tensor) -> torch.Tensor:
        if users.shape != items.shape:
            raise ValueError(f"users and items differ in length: {len(users)} vs {len(items)}")
        dot = (self.user_emb(users) * self.item_emb(items)).sum(dim=1)
        return (
            self.global_mean
            + self.user_bias(users).squeeze(1)
            + self.item_bias(items).squeeze(1)
            + dot
        )

    def score_items(self, users: torch.Tensor) -> torch.Tensor:
        """The full prediction of every item for each of `users`: shape (U, n_items).

        Entry [i, j] equals `forward(users[i], j)` (I7: mean and user bias kept, so there
        is one definition of a score). No `no_grad` here: the caller decides.
        """
        items = self.item_emb.weight  # (n_items, dim)
        return (
            self.global_mean
            + self.user_bias(users)  # (U, 1)
            + self.item_bias.weight.squeeze(1)[None, :]  # (1, n_items)
            + self.user_emb(users) @ items.T
        )

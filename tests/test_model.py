import pytest
import torch

from movie_recommender.model import MatrixFactorization


def _set_weights(model: MatrixFactorization) -> None:
    with torch.no_grad():
        model.user_emb.weight.copy_(torch.tensor([[1.0, 2.0], [0.5, -1.0], [3.0, 0.0]]))
        model.item_emb.weight.copy_(torch.tensor([[0.5, 1.0], [2.0, 2.0], [-1.0, 4.0], [0.0, 1.0]]))
        model.user_bias.weight.copy_(torch.tensor([[0.1], [0.2], [-0.3]]))
        model.item_bias.weight.copy_(torch.tensor([[0.4], [-0.5], [0.6], [0.7]]))


@pytest.fixture
def model():
    m = MatrixFactorization(3, 4, dim=2, global_mean=3.5)
    _set_weights(m)
    return m.eval()


def test_forward_matches_hand_computed_value(model):
    users = torch.tensor([0, 1, 2, 0, 1])
    items = torch.tensor([0, 1, 2, 3, 3])
    # mean + b_u + b_i + u.v, each term non-zero and distinct
    expected = torch.tensor(
        [
            3.5 + 0.1 + 0.4 + (0.5 + 2.0),  # 6.5
            3.5 + 0.2 - 0.5 + (1.0 - 2.0),  # 2.2
            3.5 - 0.3 + 0.6 + (-3.0 + 0.0),  # 0.8
            3.5 + 0.1 + 0.7 + (0.0 + 2.0),  # 6.3
            3.5 + 0.2 + 0.7 + (0.0 - 1.0),  # 3.4
        ]
    )
    out = model(users, items)
    assert out.shape == (5,)
    assert out.dtype == torch.float32
    assert torch.allclose(out, expected, atol=1e-6)


def test_batch_of_one(model):
    out = model(torch.tensor([2]), torch.tensor([1]))
    assert out.shape == (1,)
    assert out.dtype == torch.float32
    assert torch.allclose(out, torch.tensor([3.5 - 0.3 - 0.5 + 6.0]), atol=1e-6)


def test_unequal_lengths_raise(model):
    with pytest.raises(ValueError, match="length"):
        model(torch.tensor([0, 1]), torch.tensor([0]))


@pytest.mark.parametrize(("u", "i"), [(3, 0), (0, 4), (-5, 0)])
def test_index_outside_tables_raises(model, u, i):
    with pytest.raises(IndexError):
        model(torch.tensor([u]), torch.tensor([i]))


def test_global_mean_is_a_buffer_not_a_parameter():
    m = MatrixFactorization(3, 4, dim=5, global_mean=3.5)
    assert "global_mean" in m.state_dict()
    assert float(m.state_dict()["global_mean"]) == 3.5
    assert all(p is not m.global_mean for p in m.parameters())
    assert len(list(m.parameters())) == 4


def test_widths_and_init():
    torch.manual_seed(0)
    m = MatrixFactorization(500, 600, dim=7)
    assert m.user_emb.weight.shape == (500, 7)
    assert m.item_emb.weight.shape == (600, 7)
    assert m.user_bias.weight.shape == (500, 1)
    assert m.item_bias.weight.shape == (600, 1)
    assert torch.count_nonzero(m.user_bias.weight) == 0
    assert torch.count_nonzero(m.item_bias.weight) == 0
    assert abs(m.user_emb.weight.std().item() - 0.1) < 0.01
    assert abs(m.user_emb.weight.mean().item()) < 0.01
    assert abs(m.item_emb.weight.std().item() - 0.1) < 0.01
    assert abs(m.item_emb.weight.mean().item()) < 0.01
    assert MatrixFactorization(2, 2).user_emb.weight.shape == (2, 32)
    assert float(MatrixFactorization(2, 2).global_mean) == 0.0


def test_eval_is_deterministic(model):
    users, items = torch.tensor([0, 1, 2]), torch.tensor([3, 2, 1])
    assert torch.equal(model(users, items), model(users, items))


# --- score_items (AC1) ---


def test_score_items_equals_forward_entry_by_entry_under_no_grad(model):
    users = torch.tensor([2, 0, 1, 0])  # unordered, with a repeat
    with torch.no_grad():
        scores = model.score_items(users)
        assert scores.shape == (4, 4) and scores.dtype == torch.float32
        for row, user in enumerate(users.tolist()):
            for item in range(4):
                single = model(torch.tensor([user]), torch.tensor([item]))
                assert scores[row, item].item() == pytest.approx(single.item(), abs=1e-6)


def test_score_items_hand_value_and_gradient_is_left_to_the_caller(model):
    # user 1, item 2: 3.5 + 0.2 + 0.6 + (-0.5 - 4.0) = -0.2
    scores = model.score_items(torch.tensor([1]))
    assert scores[0, 2].item() == pytest.approx(-0.2, abs=1e-6)
    assert scores.requires_grad  # no no_grad inside: the caller decides

import pytest

from movie_recommender.config import data_dir


@pytest.mark.needs_data
def test_u_data_has_100000_ratings():
    with open(data_dir() / "u.data", encoding="latin-1") as f:
        assert sum(1 for _ in f) == 100_000

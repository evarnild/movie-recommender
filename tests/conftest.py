import pytest

from movie_recommender.config import data_dir

SKIP_REASON = "MovieLens 100K not found"


def pytest_collection_modifyitems(config, items):
    if (data_dir() / "u.data").is_file():
        return
    skip = pytest.mark.skip(reason=SKIP_REASON)
    for item in items:
        if "needs_data" in item.keywords:
            item.add_marker(skip)

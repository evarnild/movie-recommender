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
    # Guard: only needs_data tests may be skipped here; a bug must fail loudly,
    # not turn the whole suite into skips (which pytest reports as success).
    wrongly_skipped = [
        item.nodeid
        for item in items
        if "needs_data" not in item.keywords and item.get_closest_marker("skip")
    ]
    if wrongly_skipped:
        raise pytest.UsageError(f"needs_data skip logic skipped other tests: {wrongly_skipped[:3]}")

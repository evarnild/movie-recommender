import pytest

from movie_recommender.config import data_dir

SKIP_REASON = "MovieLens 100K not found"


def pytest_collection_modifyitems(config, items):
    if (data_dir() / "u.data").is_file():
        return
    skip = pytest.mark.skip(reason=SKIP_REASON)
    for item in items:
        if item.get_closest_marker("needs_data"):
            item.add_marker(skip)
    # Guard: this hook may skip only needs_data tests; a bug must fail loudly,
    # not turn the whole suite into skips (which pytest reports as success).
    # An author's own skip with another reason stays legal.
    wrongly_skipped = [
        item.nodeid
        for item in items
        if not item.get_closest_marker("needs_data")
        and any(m.kwargs.get("reason") == SKIP_REASON for m in item.iter_markers("skip"))
    ]
    if wrongly_skipped:
        raise pytest.UsageError(f"needs_data skip logic skipped other tests: {wrongly_skipped[:3]}")

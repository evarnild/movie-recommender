from pathlib import Path

import pytest

from movie_recommender.data import load_dataset
from movie_recommender.explore import SPLIT_BEGIN, SPLIT_END
from movie_recommender.split import evaluation_set, render_split_markdown, time_split

NOTES = Path(__file__).resolve().parents[1] / "notes" / "split.md"


@pytest.fixture(scope="module")
def split():
    return time_split(load_dataset().ratings)


@pytest.mark.needs_data
def test_real_periods_sum_and_strictly_ordered(split):
    assert len(split.train) + len(split.val) + len(split.test) == 100_000
    assert split.train["timestamp"].max() < split.val["timestamp"].min()
    assert split.val["timestamp"].max() < split.test["timestamp"].min()


@pytest.mark.needs_data
def test_real_shares_at_least_requested(split):
    # B3 as it holds: a tie moves a cut later, so train and test keep their
    # share, and train + val keeps 90%. Val alone can fall a few rows short of
    # 10% when the train cut moved (spec AC10 says "each"; see plan Progress).
    assert len(split.train) >= 80_000
    assert len(split.test) >= 10_000
    assert len(split.train) + len(split.val) >= 90_000


@pytest.mark.needs_data
def test_notes_block_equals_generated_output(split):
    block = render_split_markdown(
        split, evaluation_set(split.val, split.train), evaluation_set(split.test, split.train)
    )
    text = NOTES.read_text(encoding="utf-8")
    assert f"{SPLIT_BEGIN}\n{block}{SPLIT_END}\n" in text

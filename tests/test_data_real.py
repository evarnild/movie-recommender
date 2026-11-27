from pathlib import Path

import pytest

from movie_recommender.data import load_dataset
from movie_recommender.explore import BEGIN, END
from movie_recommender.stats import render_markdown, summarize

NOTES = Path(__file__).resolve().parents[1] / "notes" / "data.md"


@pytest.fixture(scope="module")
def dataset():
    return load_dataset()


@pytest.mark.needs_data
def test_real_counts_and_contiguous_indices(dataset):
    assert dataset.n_users == 943
    assert dataset.n_items == 1682
    assert len(dataset.ratings) == 100_000
    assert dataset.genres.shape == (1682, 19)
    assert sorted(dataset.ratings["user_idx"].unique().tolist()) == list(range(943))
    assert sorted(dataset.ratings["item_idx"].unique().tolist()) == list(range(1682))
    assert dataset.item_ids[dataset.ratings["item_idx"]].tolist() == (
        dataset.items["item_id"].iloc[dataset.ratings["item_idx"]].tolist()
    )


@pytest.mark.needs_data
def test_notes_block_matches_generated_output(dataset):
    text = NOTES.read_text(encoding="utf-8")
    block = text.split(BEGIN, 1)[1].split(END, 1)[0]
    assert block.strip("\n") == render_markdown(summarize(dataset)).strip("\n")

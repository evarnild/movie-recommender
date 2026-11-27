"""Load MovieLens 100K and reindex it (I/O layer).

The loaders read one file each from an explicit path. `build_dataset` is the
pure reindexing step: no file access, so it is tested on small frames.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from pandas import DataFrame

from movie_recommender.config import data_dir

_RATING_COLUMNS = ["user_id", "item_id", "rating", "timestamp"]
_ITEM_COLUMNS = [0, 1, 2, *range(5, 24)]  # skip video release date (3) and IMDb URL (4)
_DATE_FORMAT = "%d-%b-%Y"


@dataclass(frozen=True)
class Dataset:
    """Ratings and items with contiguous 0-based indices."""

    ratings: DataFrame  # user_idx, item_idx, rating, timestamp; input row order
    items: DataFrame  # item_id, title, release_date; row i is item_idx i
    user_ids: np.ndarray  # original user id at position user_idx
    item_ids: np.ndarray  # original item id at position item_idx
    genre_names: tuple[str, ...]
    genres: np.ndarray  # (n_items, n_genres) uint8, 0 or 1

    @property
    def n_users(self) -> int:
        return len(self.user_ids)

    @property
    def n_items(self) -> int:
        return len(self.item_ids)


def load_ratings(path: Path) -> DataFrame:
    """Read u.data: tab-separated, no header, integer columns."""
    ratings: DataFrame = pd.read_csv(
        path, sep="\t", header=None, names=_RATING_COLUMNS, dtype="int64"
    )
    return ratings


def load_genres(path: Path) -> tuple[str, ...]:
    """Read u.genre and return the genre names in file order (position = genre id)."""
    genres: DataFrame = pd.read_csv(
        path, sep="|", header=None, names=["genre_name", "genre_id"], encoding="latin-1"
    )
    return tuple(genres["genre_name"].tolist())


def load_items(path: Path, genre_names: tuple[str, ...] | list[str]) -> DataFrame:
    """Read u.item (latin-1): id, title, release date (NaT if blank), one 0/1 column per genre."""
    items: DataFrame = pd.read_csv(
        path,
        sep="|",
        header=None,
        usecols=_ITEM_COLUMNS,
        names=["item_id", "title", "release_date", *genre_names],
        dtype={"item_id": "int64", "release_date": "str"},
        encoding="latin-1",
        quoting=3,  # csv.QUOTE_NONE: titles are raw text
    )
    raw = items["release_date"]
    parsed = pd.to_datetime(raw, format=_DATE_FORMAT, errors="coerce")
    bad = raw.notna() & parsed.isna()
    if bad.any():
        first = items[bad].iloc[0]
        raise ValueError(
            f"unparsable release date {first['release_date']!r} for item {first['item_id']}"
        )
    items["release_date"] = parsed
    return items


def _check_inputs(ratings: DataFrame, items: DataFrame, genre_names: tuple[str, ...]) -> None:
    for column in _RATING_COLUMNS:
        if not pd.api.types.is_integer_dtype(ratings[column]):
            raise ValueError(f"ratings column {column!r} is not integer ({ratings[column].dtype})")
    if not pd.api.types.is_integer_dtype(items["item_id"]):
        raise ValueError(f"items column 'item_id' is not integer ({items['item_id'].dtype})")

    duplicated = items["item_id"].duplicated()
    if duplicated.any():
        raise ValueError(f"duplicate item id {items['item_id'][duplicated].iloc[0]} in items")
    for name in genre_names:
        if name not in items.columns:
            raise ValueError(f"genre column {name!r} is missing from items")
        bad = ~items[name].isin([0, 1])
        if bad.any():
            row = items[bad].iloc[0]
            value, item_id = row[name], row["item_id"]
            raise ValueError(f"genre column {name!r} holds {value} for item {item_id}, not 0 or 1")

    unknown = ~ratings["item_id"].isin(items["item_id"])
    if unknown.any():
        raise ValueError(f"rating for item id {ratings['item_id'][unknown].iloc[0]} not in items")
    out_of_range = ~ratings["rating"].between(1, 5)
    if out_of_range.any():
        raise ValueError(f"rating {ratings['rating'][out_of_range].iloc[0]} is outside 1-5")
    pairs = ratings.duplicated(["user_id", "item_id"])
    if pairs.any():
        row = ratings[pairs].iloc[0]
        raise ValueError(f"duplicate rating for user {row['user_id']}, item {row['item_id']}")


def build_dataset(
    ratings: DataFrame, items: DataFrame, genre_names: tuple[str, ...] | list[str]
) -> Dataset:
    """Map original ids to contiguous indices (ascending id) and build the genre matrix.

    Users are those in `ratings`; items are all of `items`, rated or not.
    """
    names = tuple(genre_names)
    _check_inputs(ratings, items, names)

    user_ids = np.sort(ratings["user_id"].unique())
    sorted_items = items.sort_values("item_id").reset_index(drop=True)
    item_ids = sorted_items["item_id"].to_numpy()

    indexed = DataFrame(
        {
            "user_idx": np.searchsorted(user_ids, ratings["user_id"].to_numpy()),
            "item_idx": np.searchsorted(item_ids, ratings["item_id"].to_numpy()),
            "rating": ratings["rating"].to_numpy(),
            "timestamp": ratings["timestamp"].to_numpy(),
        }
    )
    return Dataset(
        ratings=indexed,
        items=sorted_items[["item_id", "title", "release_date"]],
        user_ids=user_ids,
        item_ids=item_ids,
        genre_names=names,
        genres=sorted_items[list(names)].to_numpy(dtype=np.uint8),
    )


def load_dataset(directory: Path | str | None = None) -> Dataset:
    """Load u.data, u.genre and u.item from `directory` (default: the configured data dir)."""
    folder = Path(directory) if directory is not None else data_dir()
    genre_names = load_genres(folder / "u.genre")
    ratings = load_ratings(folder / "u.data")
    items = load_items(folder / "u.item", genre_names)
    return build_dataset(ratings, items, genre_names)

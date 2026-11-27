import numpy as np
import pandas as pd
import pytest
from fixtures import GENRES, ITEMS, RATINGS, flags, write_movielens

from movie_recommender.data import (
    Dataset,
    build_dataset,
    load_dataset,
    load_genres,
    load_items,
    load_ratings,
)


def _raw(tmp_path):
    write_movielens(tmp_path)
    genre_names = load_genres(tmp_path / "u.genre")
    ratings = load_ratings(tmp_path / "u.data")
    items = load_items(tmp_path / "u.item", genre_names)
    return ratings, items, genre_names


def _ratings_frame(rows):
    return pd.DataFrame(rows, columns=["user_id", "item_id", "rating", "timestamp"], dtype="int64")


def _items_frame(item_ids, genre_names=GENRES):
    data = {"item_id": item_ids, "title": [f"t{i}" for i in item_ids]}
    data["release_date"] = pd.to_datetime([None] * len(item_ids))
    for g in genre_names:
        data[g] = [0] * len(item_ids)
    return pd.DataFrame(data)


# --- loaders (AC1, AC2) ---


def test_load_ratings_columns_dtypes_values(tmp_path):
    write_movielens(tmp_path)
    ratings = load_ratings(tmp_path / "u.data")
    assert list(ratings.columns) == ["user_id", "item_id", "rating", "timestamp"]
    assert all(dtype == np.int64 for dtype in ratings.dtypes)
    assert ratings.to_numpy().tolist() == [list(r) for r in RATINGS]


def test_load_genres_keeps_file_order(tmp_path):
    write_movielens(tmp_path)
    names = load_genres(tmp_path / "u.genre")
    assert list(names) == GENRES
    assert len(names) == 19


def test_load_items_latin1_nat_and_flags(tmp_path):
    write_movielens(tmp_path)
    items = load_items(tmp_path / "u.item", load_genres(tmp_path / "u.genre"))
    assert list(items.columns) == ["item_id", "title", "release_date", *GENRES]
    assert items["item_id"].tolist() == [i[0] for i in ITEMS]
    assert items["title"].tolist() == [i[1] for i in ITEMS]
    assert "Caf\xe9 (1994)" in items["title"].tolist()
    assert items["release_date"].isna().tolist() == [False, False, False, True]
    assert items["release_date"].iloc[0] == pd.Timestamp("1996-03-15")
    assert items[GENRES].to_numpy().tolist() == [flags(i[3]) for i in ITEMS]


def test_load_items_bad_release_date_raises_naming_value(tmp_path):
    bad = [*ITEMS[:3], (20, "Bad (1994)", "not-a-date", [])]
    write_movielens(tmp_path, items=bad)
    with pytest.raises(ValueError, match="not-a-date"):
        load_items(tmp_path / "u.item", load_genres(tmp_path / "u.genre"))


def test_loaders_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_ratings(tmp_path / "u.data")
    with pytest.raises(FileNotFoundError):
        load_genres(tmp_path / "u.genre")
    with pytest.raises(FileNotFoundError):
        load_items(tmp_path / "u.item", GENRES)


# --- build_dataset (AC3, AC4, AC5, AC6) ---


def test_indices_contiguous_sorted_and_round_trip(tmp_path):
    ratings, items, genre_names = _raw(tmp_path)
    ds = build_dataset(ratings, items, genre_names)
    assert isinstance(ds, Dataset)
    assert sorted(ds.ratings["user_idx"].unique().tolist()) == [0, 1, 2]
    assert sorted(ds.ratings["item_idx"].unique().tolist()) == [0, 1, 2]  # 40 is unrated
    assert ds.user_ids.tolist() == [5, 9, 12]
    assert ds.item_ids.tolist() == [10, 20, 30, 40]
    assert ds.n_users == 3
    assert ds.n_items == 4
    assert ds.ratings["user_idx"].tolist() == [1, 0, 2, 0, 1]
    assert ds.ratings["item_idx"].tolist() == [1, 0, 2, 1, 0]
    assert ds.user_ids[ds.ratings["user_idx"]].tolist() == ratings["user_id"].tolist()
    assert ds.item_ids[ds.ratings["item_idx"]].tolist() == ratings["item_id"].tolist()


def test_ratings_keep_input_order_and_columns(tmp_path):
    ratings, items, genre_names = _raw(tmp_path)
    ds = build_dataset(ratings, items, genre_names)
    assert list(ds.ratings.columns) == ["user_idx", "item_idx", "rating", "timestamp"]
    assert ds.ratings["rating"].tolist() == [r[2] for r in RATINGS]
    assert ds.ratings["timestamp"].tolist() == [r[3] for r in RATINGS]
    assert list(ds.ratings.index) == list(range(len(RATINGS)))


def test_items_reindexed_by_item_idx(tmp_path):
    ratings, items, genre_names = _raw(tmp_path)
    ds = build_dataset(ratings, items, genre_names)
    assert list(ds.items.columns) == ["item_id", "title", "release_date"]
    assert list(ds.items.index) == [0, 1, 2, 3]
    assert ds.items["item_id"].tolist() == [10, 20, 30, 40]
    titles = ["First (1995)", "Caf\xe9 (1994)", "Third (1996)", "Unrated (1997)"]
    assert ds.items["title"].tolist() == titles
    assert pd.isna(ds.items["release_date"].iloc[1])


def test_unrated_item_kept(tmp_path):
    ratings, items, genre_names = _raw(tmp_path)
    ds = build_dataset(ratings, items, genre_names)
    assert 40 in ds.item_ids.tolist()
    assert 3 not in set(ds.ratings["item_idx"])
    assert ds.n_items == 4
    assert ds.genres[3].tolist() == flags([5])


def test_genre_matrix_shape_dtype_rows(tmp_path):
    ratings, items, genre_names = _raw(tmp_path)
    ds = build_dataset(ratings, items, genre_names)
    assert ds.genre_names == tuple(GENRES)
    assert ds.genres.shape == (4, 19)
    assert ds.genres.dtype == np.uint8
    by_id = {i[0]: flags(i[3]) for i in ITEMS}
    for idx, item_id in enumerate(ds.item_ids.tolist()):
        assert ds.genres[idx].tolist() == by_id[item_id]


def test_build_dataset_does_not_mutate_inputs(tmp_path):
    ratings, items, genre_names = _raw(tmp_path)
    r0, i0 = ratings.copy(), items.copy()
    build_dataset(ratings, items, genre_names)
    pd.testing.assert_frame_equal(ratings, r0)
    pd.testing.assert_frame_equal(items, i0)


def test_error_rating_item_not_in_items():
    ratings = _ratings_frame([(1, 77, 3, 1)])
    with pytest.raises(ValueError, match="77"):
        build_dataset(ratings, _items_frame([1, 2]), GENRES)


@pytest.mark.parametrize("bad", [0, 6])
def test_error_rating_out_of_range(bad):
    ratings = _ratings_frame([(1, 1, 3, 1), (2, 1, bad, 1)])
    with pytest.raises(ValueError, match=str(bad)):
        build_dataset(ratings, _items_frame([1]), GENRES)


def test_error_duplicate_user_item_pair():
    ratings = _ratings_frame([(1, 1, 3, 1), (4, 2, 3, 1), (4, 2, 5, 2)])
    with pytest.raises(ValueError, match=r"duplicate.*user 4.*item 2"):
        build_dataset(ratings, _items_frame([1, 2]), GENRES)


def test_error_duplicate_item_id():
    with pytest.raises(ValueError, match=r"duplicate item id 2\b"):
        build_dataset(_ratings_frame([(1, 1, 3, 1)]), _items_frame([1, 2, 2]), GENRES)


def test_error_genre_column_missing():
    items = _items_frame([1]).drop(columns=["Western"])
    with pytest.raises(ValueError, match="Western"):
        build_dataset(_ratings_frame([(1, 1, 3, 1)]), items, GENRES)


def test_error_genre_value_not_zero_one():
    items = _items_frame([1, 2])
    items.loc[1, "Drama"] = 2
    with pytest.raises(ValueError, match=r"'Drama' holds 2 for item 2"):
        build_dataset(_ratings_frame([(1, 1, 3, 1)]), items, GENRES)


@pytest.mark.parametrize("column", ["user_id", "item_id", "rating", "timestamp"])
def test_error_float_ratings_column(column):
    ratings = _ratings_frame([(1, 1, 3, 1)])
    ratings[column] = ratings[column].astype("float64")
    with pytest.raises(ValueError, match=f"ratings column '{column}'"):
        build_dataset(ratings, _items_frame([1]), GENRES)


def test_error_float_items_item_id():
    items = _items_frame([1])
    items["item_id"] = items["item_id"].astype("float64")
    with pytest.raises(ValueError, match="items column 'item_id'"):
        build_dataset(_ratings_frame([(1, 1, 3, 1)]), items, GENRES)


def test_error_non_integer_rating_dtype():
    ratings = _ratings_frame([(1, 1, 3, 1)])
    ratings["rating"] = ratings["rating"].astype("float64")
    with pytest.raises(ValueError, match="rating"):
        build_dataset(ratings, _items_frame([1]), GENRES)


# --- load_dataset (AC7) and the path wiring carried over from §1 ---


def test_load_dataset_explicit_directory(tmp_path, monkeypatch):
    empty = tmp_path / "empty"
    empty.mkdir()
    real = tmp_path / "real"
    real.mkdir()
    write_movielens(real)
    monkeypatch.setenv("MOVIELENS_DIR", str(empty))
    ds = load_dataset(real)
    assert isinstance(ds, Dataset)
    assert ds.item_ids.tolist() == [10, 20, 30, 40]


@pytest.mark.parametrize("missing", ["u.data", "u.genre", "u.item"])
def test_load_dataset_missing_file(tmp_path, missing):
    write_movielens(tmp_path)
    (tmp_path / missing).unlink()
    with pytest.raises(FileNotFoundError):
        load_dataset(tmp_path)


def test_load_dataset_reads_from_data_dir(monkeypatch, tmp_path):
    # Replaces tests/test_data_paths.py (§1): the same path-wiring assertions
    # (u.data ratings, u.item ids and latin-1 titles, u.genre names), now
    # through load_dataset(). A loader reading the wrong file fails here.
    write_movielens(tmp_path)
    monkeypatch.setenv("MOVIELENS_DIR", str(tmp_path))
    ds = load_dataset()
    assert ds.user_ids.tolist() == [5, 9, 12]
    assert ds.item_ids.tolist() == [10, 20, 30, 40]
    assert ds.ratings["rating"].tolist() == [3, 4, 5, 2, 1]
    assert ds.items["title"].tolist()[1] == "Caf\xe9 (1994)"
    assert ds.genre_names == tuple(GENRES)

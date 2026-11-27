from movie_recommender.data import load_items, load_ratings

GENRES = ["unknown", "Action", "Adventure", "Animation", "Children's", "Comedy", "Crime",
          "Documentary", "Drama", "Fantasy", "Film-Noir", "Horror", "Musical", "Mystery",
          "Romance", "Sci-Fi", "Thriller", "War", "Western"]


def _write_synthetic(folder):
    (folder / "u.data").write_text("1\t10\t4\t881250949\n2\t20\t3\t881250950\n")
    (folder / "u.genre").write_text("".join(f"{g}|{i}\n" for i, g in enumerate(GENRES)))
    flags = "|".join(["0"] * len(GENRES))
    rows = [
        f"1|Caf\xe9 Society (1995)|01-Jan-1995||http://x|{flags}\n",
        f"2|Other (1996)|01-Jan-1996||http://y|{flags}\n",
    ]
    (folder / "u.item").write_bytes("".join(rows).encode("latin-1"))


def test_loaders_read_from_data_dir(monkeypatch, tmp_path):
    _write_synthetic(tmp_path)
    monkeypatch.setenv("MOVIELENS_DIR", str(tmp_path))
    ratings = load_ratings()
    assert ratings["user_id"].tolist() == [1, 2]
    assert ratings["item_id"].tolist() == [10, 20]
    assert ratings["rating"].tolist() == [4, 3]
    items = load_items()
    assert items["item_id"].tolist() == [1, 2]
    assert items["title"].tolist() == ["Café Society (1995)", "Other (1996)"]
    assert list(items.columns[3:]) == GENRES

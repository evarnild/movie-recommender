"""A tiny synthetic MovieLens directory for tests (no real data).

Ids are deliberately not contiguous and the ratings are not sorted, so a test
that passes only because idx == id - 1 cannot pass here.
"""

GENRES = [
    "unknown", "Action", "Adventure", "Animation", "Children's", "Comedy", "Crime",
    "Documentary", "Drama", "Fantasy", "Film-Noir", "Horror", "Musical", "Mystery",
    "Romance", "Sci-Fi", "Thriller", "War", "Western",
]  # fmt: skip

# (user_id, item_id, rating, timestamp), in file order (unsorted on purpose).
RATINGS = [
    (9, 20, 3, 881250950),
    (5, 10, 4, 881250949),
    (12, 30, 5, 881250951),
    (5, 20, 2, 881250952),
    (9, 10, 1, 881250953),
]

# Item 40 has no rating. Item 20 has a blank release date and a non-ASCII title.
# (item_id, title, release_date text, indices of the genres flagged 1)
ITEMS = [
    (30, "Third (1996)", "15-Mar-1996", [0, 18]),
    (10, "First (1995)", "01-Jan-1995", [1, 2]),
    (40, "Unrated (1997)", "01-Jan-1997", [5]),
    (20, "Caf\xe9 (1994)", "", [3, 4, 5]),
]


def flags(on: list[int]) -> list[int]:
    return [1 if g in on else 0 for g in range(len(GENRES))]


def write_movielens(folder, ratings=RATINGS, items=ITEMS, genres=GENRES):
    """Write u.data, u.genre and a latin-1 u.item under `folder`."""
    (folder / "u.data").write_text("".join("\t".join(map(str, r)) + "\n" for r in ratings))
    (folder / "u.genre").write_text("".join(f"{g}|{i}\n" for i, g in enumerate(genres)) + "\n")
    rows = []
    for item_id, title, date, on in items:
        cols = [str(item_id), title, date, "", f"http://example/{item_id}"]
        cols += [str(f) for f in flags(on)]
        rows.append("|".join(cols) + "\n")
    (folder / "u.item").write_bytes("".join(rows).encode("latin-1"))

import pandas as pd
from pandas import DataFrame, Series


def load_ratings() -> DataFrame:
    ratings: DataFrame = pd.read_csv(
        'c:/users/eric/src/movie-recommender/data/ml-100k/u.data',
        sep="\t",
        names=["user_id", "item_id", "rating", "timestamp"],
        header=None,)
    return ratings

def load_items() -> DataFrame:
    genres: DataFrame = pd.read_csv(
        'c:/users/eric/src/movie-recommender/data/ml-100k/u.genre',
        sep="|",
        names=["genre_name", "genre_id"],)
    items: DataFrame = pd.read_csv(
        'c:/users/eric/src/movie-recommender/data/ml-100k/u.item',
        sep="|",
        header=None,
        usecols=[0, 1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23],
        names=["item_id", "title", "release_date"] + genres["genre_name"].tolist(),
        encoding="latin-1")
    return items

def load_data() -> tuple[DataFrame, DataFrame]:
    ratings: DataFrame = load_ratings()
    items: DataFrame = load_items()
    return ratings, items

def main():
    ratings, items = load_data()
    print(ratings.head())

if __name__ == '__main__':
    main()
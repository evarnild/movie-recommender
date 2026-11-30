"""Print the data summary, or write it into a notes file (I/O layer).

python -m movie_recommender.explore
python -m movie_recommender.explore --write notes/data.md
python -m movie_recommender.explore --split --write notes/split.md
python -m movie_recommender.explore --baseline --write notes/results.md
python -m movie_recommender.explore --train --write notes/results.md
python -m movie_recommender.explore --rank --write notes/results.md
python -m movie_recommender.explore --mmr --write notes/results.md
"""

import argparse
from pathlib import Path

import numpy as np
import torch
from pandas import DataFrame

from movie_recommender.baseline import recommend_popular
from movie_recommender.config import checkpoint_dir, figure_path
from movie_recommender.data import Dataset, load_dataset
from movie_recommender.metrics import (
    Metrics,
    evaluate,
    relevant_by_user,
    render_mmr_markdown,
    render_ranking_markdown,
    render_results_markdown,
    top_decile_items,
)
from movie_recommender.model import MatrixFactorization
from movie_recommender.plots import plot_tradeoff, save_figure
from movie_recommender.ranking import (
    recommend_by_scores,
    seen_matrix,
    top_k_masked,
    warm_items,
)
from movie_recommender.rerank import cosine_similarity, jaccard_similarity, rerank_users
from movie_recommender.split import (
    EvalSet,
    Split,
    evaluation_set,
    render_split_markdown,
    time_split,
)
from movie_recommender.stats import render_markdown, render_mf_markdown, summarize
from movie_recommender.train import TrainConfig, load_model, train_bpr, train_mf

BEGIN = "<!-- explore:begin -->"
END = "<!-- explore:end -->"
SPLIT_BEGIN = "<!-- split:begin -->"
SPLIT_END = "<!-- split:end -->"
BASELINE_BEGIN = "<!-- baseline:begin -->"
BASELINE_END = "<!-- baseline:end -->"
MF_BEGIN = "<!-- mf:begin -->"
MF_END = "<!-- mf:end -->"
RANK_BEGIN = "<!-- rank:begin -->"
RANK_END = "<!-- rank:end -->"
MMR_BEGIN = "<!-- mmr:begin -->"
MMR_END = "<!-- mmr:end -->"
K = 10  # the cut-off of the results table (validation only, never test)
CANDIDATES = 50  # the model's top list that MMR re-ranks down to K
LAMBDAS = (1.0, 0.9, 0.8, 0.7, 0.6, 0.5)  # the sweep, from the plain list towards diversity


def splice_block(text: str, block: str, begin: str = BEGIN, end: str = END) -> str:
    """Put `block` between the markers in `text`; append the markers if there are none."""
    marked = f"{begin}\n{block}{end}\n"
    has_begin, has_end = begin in text, end in text
    if has_begin != has_end or text.count(begin) > 1 or text.count(end) > 1:
        raise ValueError(f"expected exactly one {begin} and one {end} marker, or none")
    if not has_begin:
        if not text:
            return marked
        separator = "" if text.endswith("\n\n") else ("\n" if text.endswith("\n") else "\n\n")
        return text + separator + marked
    head, rest = text.split(begin, 1)
    if end not in rest:
        raise ValueError(f"{end} comes before {begin}")
    tail = rest.split(end, 1)[1]
    return head + marked[: -len("\n")] + tail


def write_block(path: Path, block: str, begin: str = BEGIN, end: str = END) -> None:
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(splice_block(text, block, begin, end))


def split_and_val(ratings: DataFrame) -> tuple[Split, EvalSet]:
    """The time split and the validation evaluation set built on its train period."""
    split = time_split(ratings)
    return split, evaluation_set(split.val, split.train)


def baseline_block(dataset: Dataset) -> str:
    split, val = split_and_val(dataset.ratings)
    recommendations = recommend_popular(split.train, val.users, K, dataset.n_items)
    metrics = evaluate(
        recommendations,
        relevant_by_user(val.relevant),
        dataset.genres,
        top_decile_items(split.train, dataset.n_items),
        dataset.n_items,
        K,
    )
    return render_results_markdown(metrics, K, val)


def mf_block(dataset: Dataset, config: TrainConfig, checkpoint_path: Path) -> str:
    """Train on the train period, early-stop on validation; the test period is never read."""
    split = time_split(dataset.ratings)
    result = train_mf(
        split.train, split.val, dataset.n_users, dataset.n_items, config, checkpoint_path
    )
    return render_mf_markdown(result)


def model_recommendations(
    model: MatrixFactorization, users: np.ndarray, train: DataFrame, dataset: Dataset
) -> dict[int, list[int]]:
    """The top-K recommendations of a trained model for `users` (eval mode, no gradients)."""
    model.eval()
    with torch.no_grad():
        scores = model.score_items(torch.tensor(users, dtype=torch.int64)).numpy()
    return recommend_by_scores(scores, users, train, dataset.n_users, dataset.n_items, K)


def rank_block(dataset: Dataset, config: TrainConfig, mse_path: Path, bpr_path: Path) -> str:
    """Popularity, MF (MSE) and MF (BPR) on the same validation users; test is never read.

    Both models train on the train period and early-stop on validation; each is then
    reloaded from its best-epoch checkpoint (`train_mf` and `train_bpr` leave it there).
    """
    split, val = split_and_val(dataset.ratings)
    train_mf(split.train, split.val, dataset.n_users, dataset.n_items, config, mse_path)
    train_bpr(split.train, split.val, dataset.n_users, dataset.n_items, config, bpr_path)
    recommendations = {
        "popularity": recommend_popular(split.train, val.users, K, dataset.n_items),
        "MF (MSE)": model_recommendations(load_model(mse_path), val.users, split.train, dataset),
        "MF (BPR)": model_recommendations(load_model(bpr_path), val.users, split.train, dataset),
    }
    popular = top_decile_items(split.train, dataset.n_items)
    relevant = relevant_by_user(val.relevant)
    rows = {
        name: evaluate(rec, relevant, dataset.genres, popular, dataset.n_items, K)
        for name, rec in recommendations.items()
    }
    return render_ranking_markdown(rows, K, val)


def mmr_rows(
    model: MatrixFactorization, dataset: Dataset, split: Split, val: EvalSet
) -> list[tuple[str, float, Metrics]]:
    """The lambda sweep over the model's top `CANDIDATES`, for each similarity.

    Both similarities re-rank the same candidate lists. They are chosen as
    `recommend_by_scores` chooses (warm items, train items masked) but kept with their
    scores, which that function does not return.
    """
    model.eval()
    with torch.no_grad():
        scores = model.score_items(torch.tensor(val.users, dtype=torch.int64)).numpy()
    users = np.asarray(val.users, dtype=np.int64)
    seen = seen_matrix(split.train, dataset.n_users, dataset.n_items)[users]
    lists = top_k_masked(scores, seen, warm_items(split.train, dataset.n_items), CANDIDATES)
    candidates = {
        int(user): (items, [float(scores[row, item]) for item in items])
        for row, (user, items) in enumerate(zip(users, lists, strict=True))
    }
    vectors = model.item_emb.weight.detach().numpy()
    popular = top_decile_items(split.train, dataset.n_items)
    relevant = relevant_by_user(val.relevant)
    similarities = {
        "genre": lambda items: jaccard_similarity(dataset.genres, items),
        "embedding": lambda items: cosine_similarity(vectors, items),
    }
    rows = []
    for name, similarity_of in similarities.items():
        for lam in LAMBDAS:
            recommendations = rerank_users(candidates, similarity_of, K, lam)
            metrics = evaluate(
                recommendations, relevant, dataset.genres, popular, dataset.n_items, K
            )
            rows.append((name, lam, metrics))
    return rows


def mmr_block(dataset: Dataset, config: TrainConfig, bpr_path: Path, figure: Path) -> str:
    """Train the BPR model (train period, early stop on validation), sweep lambda, draw the
    figure to `figure` and return the Markdown block; the test period is never read."""
    split, val = split_and_val(dataset.ratings)
    train_bpr(split.train, split.val, dataset.n_users, dataset.n_items, config, bpr_path)
    rows = mmr_rows(load_model(bpr_path), dataset, split, val)
    save_figure(plot_tradeoff(rows, k=K), figure)
    return render_mmr_markdown(rows, K, val)


def main(
    argv: list[str] | None = None,
    *,
    train_config: TrainConfig | None = None,
    checkpoint_path: Path | None = None,
    bpr_checkpoint_path: Path | None = None,
) -> int:
    """`train_config` and the checkpoint paths are for tests (no command-line flags)."""
    parser = argparse.ArgumentParser(prog="movie_recommender.explore", description=__doc__)
    parser.add_argument("--write", type=Path, help="write the block between the markers in FILE")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--split", action="store_true", help="report the time split instead of the data summary"
    )
    mode.add_argument(
        "--baseline", action="store_true", help="report the popularity baseline on validation"
    )
    mode.add_argument(
        "--train",
        action="store_true",
        help="train the matrix factorisation, report validation RMSE",
    )
    mode.add_argument(
        "--rank",
        action="store_true",
        help="compare popularity, MF (MSE) and MF (BPR) on validation ranking metrics",
    )
    mode.add_argument(
        "--mmr",
        action="store_true",
        help="re-rank the BPR model's top 50 with MMR, sweep lambda, draw the trade-off figure",
    )
    parser.add_argument(
        "--figure", type=Path, help="with --mmr: write the PNG to FILE (default: the notes figure)"
    )
    args = parser.parse_args(argv)
    if args.figure is not None and not args.mmr:
        parser.error("--figure only goes with --mmr")

    dataset = load_dataset()
    if args.split:
        split, val = split_and_val(dataset.ratings)
        block = render_split_markdown(split, val, evaluation_set(split.test, split.train))
        begin, end = SPLIT_BEGIN, SPLIT_END
    elif args.baseline:
        block = baseline_block(dataset)
        begin, end = BASELINE_BEGIN, BASELINE_END
    elif args.train:
        block = mf_block(
            dataset, train_config or TrainConfig(), checkpoint_path or checkpoint_dir() / "mf.pt"
        )
        begin, end = MF_BEGIN, MF_END
    elif args.rank:
        block = rank_block(
            dataset,
            train_config or TrainConfig(),
            checkpoint_path or checkpoint_dir() / "mf.pt",
            bpr_checkpoint_path or checkpoint_dir() / "mf_bpr.pt",
        )
        begin, end = RANK_BEGIN, RANK_END
    elif args.mmr:
        block = mmr_block(
            dataset,
            train_config or TrainConfig(),
            bpr_checkpoint_path or checkpoint_dir() / "mf_bpr.pt",
            args.figure or figure_path(),
        )
        begin, end = MMR_BEGIN, MMR_END
    else:
        block = render_markdown(summarize(dataset))
        begin, end = BEGIN, END
    print(block, end="")
    if args.write is not None:
        write_block(args.write, block, begin, end)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

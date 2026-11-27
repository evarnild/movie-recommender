"""Print the data summary, or write it into a notes file (I/O layer).

python -m movie_recommender.explore
python -m movie_recommender.explore --write notes/data.md
python -m movie_recommender.explore --split --write notes/split.md
python -m movie_recommender.explore --baseline --write notes/results.md
"""

import argparse
from pathlib import Path

from pandas import DataFrame

from movie_recommender.baseline import recommend_popular
from movie_recommender.data import Dataset, load_dataset
from movie_recommender.metrics import (
    evaluate,
    relevant_by_user,
    render_results_markdown,
    top_decile_items,
)
from movie_recommender.split import (
    EvalSet,
    Split,
    evaluation_set,
    render_split_markdown,
    time_split,
)
from movie_recommender.stats import render_markdown, summarize

BEGIN = "<!-- explore:begin -->"
END = "<!-- explore:end -->"
SPLIT_BEGIN = "<!-- split:begin -->"
SPLIT_END = "<!-- split:end -->"
BASELINE_BEGIN = "<!-- baseline:begin -->"
BASELINE_END = "<!-- baseline:end -->"
K = 10  # the cut-off of the results table (validation only, never test)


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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="movie_recommender.explore", description=__doc__)
    parser.add_argument("--write", type=Path, help="write the block between the markers in FILE")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--split", action="store_true", help="report the time split instead of the data summary"
    )
    mode.add_argument(
        "--baseline", action="store_true", help="report the popularity baseline on validation"
    )
    args = parser.parse_args(argv)

    dataset = load_dataset()
    if args.split:
        split, val = split_and_val(dataset.ratings)
        block = render_split_markdown(split, val, evaluation_set(split.test, split.train))
        begin, end = SPLIT_BEGIN, SPLIT_END
    elif args.baseline:
        block = baseline_block(dataset)
        begin, end = BASELINE_BEGIN, BASELINE_END
    else:
        block = render_markdown(summarize(dataset))
        begin, end = BEGIN, END
    print(block, end="")
    if args.write is not None:
        write_block(args.write, block, begin, end)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

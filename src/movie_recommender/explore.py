"""Print the data summary, or write it into a notes file (I/O layer).

python -m movie_recommender.explore
python -m movie_recommender.explore --write notes/data.md
python -m movie_recommender.explore --split --write notes/split.md
"""

import argparse
from pathlib import Path

from movie_recommender.data import load_dataset
from movie_recommender.split import evaluation_set, render_split_markdown, time_split
from movie_recommender.stats import render_markdown, summarize

BEGIN = "<!-- explore:begin -->"
END = "<!-- explore:end -->"
SPLIT_BEGIN = "<!-- split:begin -->"
SPLIT_END = "<!-- split:end -->"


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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="movie_recommender.explore", description=__doc__)
    parser.add_argument("--write", type=Path, help="write the block between the markers in FILE")
    parser.add_argument(
        "--split", action="store_true", help="report the time split instead of the data summary"
    )
    args = parser.parse_args(argv)

    dataset = load_dataset()
    if args.split:
        split = time_split(dataset.ratings)
        block = render_split_markdown(
            split, evaluation_set(split.val, split.train), evaluation_set(split.test, split.train)
        )
        begin, end = SPLIT_BEGIN, SPLIT_END
    else:
        block = render_markdown(summarize(dataset))
        begin, end = BEGIN, END
    print(block, end="")
    if args.write is not None:
        write_block(args.write, block, begin, end)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

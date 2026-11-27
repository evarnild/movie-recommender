"""Print the data summary, or write it into a notes file (I/O layer).

python -m movie_recommender.explore
python -m movie_recommender.explore --write notes/data.md
"""

import argparse
from pathlib import Path

from movie_recommender.data import load_dataset
from movie_recommender.stats import render_markdown, summarize

BEGIN = "<!-- explore:begin -->"
END = "<!-- explore:end -->"


def splice_block(text: str, block: str) -> str:
    """Put `block` between the markers in `text`; append the markers if there are none."""
    marked = f"{BEGIN}\n{block}{END}\n"
    has_begin, has_end = BEGIN in text, END in text
    if has_begin != has_end or text.count(BEGIN) > 1 or text.count(END) > 1:
        raise ValueError(f"expected exactly one {BEGIN} and one {END} marker, or none")
    if not has_begin:
        if not text:
            return marked
        separator = "" if text.endswith("\n\n") else ("\n" if text.endswith("\n") else "\n\n")
        return text + separator + marked
    head, rest = text.split(BEGIN, 1)
    if END not in rest:
        raise ValueError(f"{END} comes before {BEGIN}")
    tail = rest.split(END, 1)[1]
    return head + marked[: -len("\n")] + tail


def write_block(path: Path, block: str) -> None:
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write(splice_block(text, block))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="movie_recommender.explore", description=__doc__)
    parser.add_argument("--write", type=Path, help="write the block between the markers in FILE")
    args = parser.parse_args(argv)

    block = render_markdown(summarize(load_dataset()))
    print(block, end="")
    if args.write is not None:
        write_block(args.write, block)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

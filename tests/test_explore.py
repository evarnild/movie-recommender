import pytest
from fixtures import write_movielens

from movie_recommender.data import load_dataset
from movie_recommender.explore import BEGIN, END, main, splice_block
from movie_recommender.stats import render_markdown, summarize


@pytest.fixture
def block(tmp_path, monkeypatch):
    data = tmp_path / "ml"
    data.mkdir()
    write_movielens(data)
    monkeypatch.setenv("MOVIELENS_DIR", str(data))
    return render_markdown(summarize(load_dataset(data)))


def test_prints_block(block, capsys):
    assert main([]) == 0
    assert capsys.readouterr().out == block


def test_write_creates_file_with_markers(block, tmp_path, capsys):
    target = tmp_path / "notes" / "data.md"
    assert main(["--write", str(target)]) == 0
    assert target.read_text(encoding="utf-8") == f"{BEGIN}\n{block}{END}\n"
    assert b"\r\n" not in target.read_bytes()
    assert capsys.readouterr().out == block


def test_write_again_keeps_outside_text_and_replaces_block(block, tmp_path):
    target = tmp_path / "data.md"
    main(["--write", str(target)])
    target.write_text(
        f"# My title\n\nintro\n\n{BEGIN}\nSTALE\n{END}\n\nMy own paragraph.\n", encoding="utf-8"
    )
    main(["--write", str(target)])
    assert target.read_text(encoding="utf-8") == (
        f"# My title\n\nintro\n\n{BEGIN}\n{block}{END}\n\nMy own paragraph.\n"
    )


def test_write_is_idempotent(block, tmp_path):
    target = tmp_path / "data.md"
    main(["--write", str(target)])
    first = target.read_bytes()
    main(["--write", str(target)])
    assert target.read_bytes() == first


def test_file_without_markers_gets_block_appended():
    assert splice_block("# Title\n", "B\n") == f"# Title\n\n{BEGIN}\nB\n{END}\n"
    assert splice_block("# Title", "B\n") == f"# Title\n\n{BEGIN}\nB\n{END}\n"


@pytest.mark.parametrize(
    "text",
    [f"{BEGIN}\nonly begin\n", f"only end\n{END}\n", f"{END}\n{BEGIN}\n", f"{BEGIN}{BEGIN}{END}"],
)
def test_broken_markers_raise(text):
    with pytest.raises(ValueError, match="marker|comes before"):
        splice_block(text, "B\n")

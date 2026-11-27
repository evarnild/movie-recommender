import re
from pathlib import Path

ABSOLUTE_PATH = re.compile(r"[A-Za-z]:[/\\]")
SRC = Path(__file__).resolve().parents[1] / "src"


def test_absolute_path_regex_catches_violations():
    assert ABSOLUTE_PATH.search("'c:/users/x/data'")
    assert ABSOLUTE_PATH.search("C:\\data")
    assert not ABSOLUTE_PATH.search("data/ml-100k/u.data")


def test_no_absolute_paths():
    offenders = [
        str(p) for p in SRC.rglob("*.py") if ABSOLUTE_PATH.search(p.read_text(encoding="utf-8"))
    ]
    assert offenders == []

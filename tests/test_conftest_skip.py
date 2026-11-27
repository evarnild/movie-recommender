from pathlib import Path

TEST_BODY = """
import pytest

@pytest.mark.needs_data
def test_marked():
    pass


def test_unmarked():
    pass
"""

CONFTEST = """
from pathlib import Path
exec(Path(r"{conftest}").read_text())
"""


def run(pytester, monkeypatch, data_path):
    monkeypatch.setenv("MOVIELENS_DIR", str(data_path))
    conftest = Path(__file__).with_name("conftest.py")
    pytester.makeconftest(CONFTEST.format(conftest=conftest))
    pytester.makeini("[pytest]\nmarkers =\n    needs_data: x\n")
    pytester.makepyfile(TEST_BODY)
    return pytester.runpytest_subprocess("-rs")


def test_skipped_when_data_absent(pytester, monkeypatch, tmp_path):
    result = run(pytester, monkeypatch, tmp_path)
    result.assert_outcomes(passed=1, skipped=1)
    result.stdout.fnmatch_lines(["*MovieLens 100K not found*"])


def test_runs_when_data_present(pytester, monkeypatch, tmp_path):
    (tmp_path / "u.data").write_text("")
    result = run(pytester, monkeypatch, tmp_path)
    result.assert_outcomes(passed=2)

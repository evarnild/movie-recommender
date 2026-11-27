from pathlib import Path

import pytest

TEST_BODY = """
import pytest

@pytest.mark.needs_data
def test_marked():
    pass


def test_unmarked():
    pass
"""

HOOK_SKIPPED_UNMARKED = """
import pytest

@pytest.mark.skip(reason="MovieLens 100K not found")
def test_unmarked_with_hook_reason():
    pass
"""

AUTHOR_SKIP = """
import pytest

@pytest.mark.skip(reason="other")
def test_author_skip():
    pass


def test_plain():
    pass
"""

CONFTEST = """
from pathlib import Path
exec(Path(r"{conftest}").read_text())
"""


def run(pytester, monkeypatch, data_path, body=TEST_BODY):
    monkeypatch.setenv("MOVIELENS_DIR", str(data_path))
    conftest = Path(__file__).with_name("conftest.py")
    pytester.makeconftest(CONFTEST.format(conftest=conftest))
    pytester.makeini("[pytest]\nmarkers =\n    needs_data: x\n")
    pytester.makepyfile(body)
    return pytester.runpytest_subprocess("-rs")


def test_skipped_when_data_absent(pytester, monkeypatch, tmp_path):
    result = run(pytester, monkeypatch, tmp_path)
    result.assert_outcomes(passed=1, skipped=1)
    result.stdout.fnmatch_lines(["*MovieLens 100K not found*"])


def test_runs_when_data_present(pytester, monkeypatch, tmp_path):
    (tmp_path / "u.data").write_text("")
    result = run(pytester, monkeypatch, tmp_path)
    result.assert_outcomes(passed=2)


def test_guard_fires_when_an_unmarked_test_carries_the_hook_skip(pytester, monkeypatch, tmp_path):
    result = run(pytester, monkeypatch, tmp_path, HOOK_SKIPPED_UNMARKED)
    assert result.ret == pytest.ExitCode.USAGE_ERROR
    result.stderr.fnmatch_lines(["*needs_data skip logic skipped other tests*"])


def test_authors_own_skip_is_legal(pytester, monkeypatch, tmp_path):
    result = run(pytester, monkeypatch, tmp_path, AUTHOR_SKIP)
    assert result.ret == pytest.ExitCode.OK
    result.assert_outcomes(passed=1, skipped=1)


def test_a_node_named_needs_data_is_not_a_data_test(pytester, monkeypatch, tmp_path):
    folder = pytester.path / "needs_data"
    folder.mkdir()
    (folder / "test_inside.py").write_text("def test_inside():\n    pass\n")
    result = run(pytester, monkeypatch, tmp_path, TEST_BODY)
    assert result.ret == pytest.ExitCode.OK
    result.assert_outcomes(passed=2, skipped=1)

from pathlib import Path

from movie_recommender.config import checkpoint_dir, data_dir


def test_env_var_wins(monkeypatch, tmp_path):
    monkeypatch.setenv("MOVIELENS_DIR", str(tmp_path))
    assert data_dir() == tmp_path


def test_unset_gives_default(monkeypatch):
    monkeypatch.delenv("MOVIELENS_DIR", raising=False)
    result = data_dir()
    assert result.parts[-2:] == ("data", "ml-100k")
    assert (result.parent.parent / "pyproject.toml").is_file()


def test_empty_gives_default(monkeypatch):
    monkeypatch.delenv("MOVIELENS_DIR", raising=False)
    default = data_dir()
    monkeypatch.setenv("MOVIELENS_DIR", "")
    assert data_dir() == default


def test_missing_dir_does_no_io(monkeypatch, tmp_path):
    missing = tmp_path / "nope"
    monkeypatch.setenv("MOVIELENS_DIR", str(missing))
    assert data_dir() == Path(missing)
    assert not missing.exists()


def test_checkpoint_dir_default_is_under_repo_root():
    result = checkpoint_dir()
    assert result.name == "checkpoints"
    assert (result.parent / "pyproject.toml").is_file()


def test_checkpoint_dir_does_no_io_and_ignores_data_override(monkeypatch, tmp_path):
    monkeypatch.setenv("MOVIELENS_DIR", str(tmp_path / "x"))
    assert checkpoint_dir() == checkpoint_dir()
    assert tmp_path not in checkpoint_dir().parents


def test_figure_path_is_the_notes_png_in_the_repo():
    from movie_recommender.config import figure_path

    path = figure_path()
    assert path.parts[-2:] == ("notes", "accuracy_vs_diversity.png")
    assert (path.parent.parent / "pyproject.toml").is_file()

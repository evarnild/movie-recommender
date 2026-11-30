import os
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]


def data_dir() -> Path:
    """Return the MovieLens 100K directory. Does no I/O."""
    override = os.environ.get("MOVIELENS_DIR")
    if override:
        return Path(override)
    return _REPO_ROOT / "data" / "ml-100k"


def checkpoint_dir() -> Path:
    """Return the (gitignored) directory for model checkpoints. Does no I/O."""
    return _REPO_ROOT / "checkpoints"


def figure_path() -> Path:
    """Return the default path of the accuracy-versus-diversity figure. Does no I/O."""
    return _REPO_ROOT / "notes" / "accuracy_vs_diversity.png"

import re
from pathlib import Path

import pytest
from architecture_check import LAYERS, check_source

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


# --- import layering (architecture.md principles 1 and 2) ---

ARCH_DOC = Path(__file__).resolve().parents[1] / "docs" / "architecture.md"
PACKAGE_DIR = SRC / "movie_recommender"


def test_compliant_snippets_pass():
    assert check_source("metrics", "import numpy as np\nfrom . import config\n") == []
    assert check_source("data", "from movie_recommender.config import data_dir\nimport os\n") == []
    assert check_source("train", "from . import metrics\nimport torch\ntorch.save(1, 'x')\n") == []
    # entry layer: explore may import the io layer (data, train) without any exception
    assert check_source("explore", "from movie_recommender.data import load_dataset\n") == []
    assert check_source("explore", "from movie_recommender import train\n") == []
    assert check_source("explore", "from . import metrics\n") == []
    assert check_source("explore", "from .config import data_dir\n") == []
    assert check_source("config", "import os\nfrom pathlib import Path\n") == []


@pytest.mark.parametrize(
    ("module", "source"),
    [
        ("metrics", "import pathlib\n"),
        ("metrics", "from os import path\n"),
        ("split", "import urllib.request\n"),
        ("model", "import sentence_transformers\n"),
        ("rerank", "from huggingface_hub import hf_hub_download\n"),
        ("baseline", "import shutil\n"),
        ("metrics", "import requests\n"),
        ("metrics", "from movie_recommender import data\n"),
        ("metrics", "from movie_recommender.data import load_ratings\n"),
        ("metrics", "from .train import fit\n"),
        ("metrics", "from . import coldstart\n"),
        ("config", "from movie_recommender import metrics\n"),
        ("config", "import movie_recommender.data\n"),
        ("data", "from movie_recommender import train\n"),
        ("data", "from .train import fit\n"),
        ("model", "import torch\ntorch.load('m.pt')\n"),
        ("model", "import torch as t\nt.save(1, 'm.pt')\n"),
        ("model", "from torch import save\n"),
        ("data", "from movie_recommender import explore\n"),
        ("explore", "from movie_recommender import mystery\n"),
        ("explore", "from .mystery import x\n"),
        ("explore", "from movie_recommender import explore\n"),
        ("train", "from movie_recommender import explore\n"),
        ("metrics", "from movie_recommender import explore\n"),
        ("config", "from movie_recommender import explore\n"),
        ("train", "from movie_recommender import data\n"),
        ("coldstart", "from .train import fit\n"),
        ("stats", "from movie_recommender.data import Dataset\n"),
        ("stats", "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from .data import X\n"),
        ("mystery", "import numpy\n"),
    ],
)
def test_violations_are_caught(module, source):
    assert check_source(module, source) != []


def test_real_tree_is_compliant():
    problems = []
    for path in sorted(PACKAGE_DIR.glob("*.py")):
        if path.name == "__init__.py":
            continue
        problems += check_source(path.stem, path.read_text(encoding="utf-8"))
    assert problems == []


def test_doc_layer_table_matches_checker():
    documented = {}
    for line in ARCH_DOC.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\s*Modules \(layer (\w+)\): (.*)$", line)
        if match:
            documented[match.group(1)] = tuple(re.findall(r"`(\w+)`", match.group(2)))
    assert documented == LAYERS


def test_recorded_exceptions_table_is_empty():
    text = ARCH_DOC.read_text(encoding="utf-8")
    section = text.split("## Recorded exceptions", 1)[1]
    rows = [ln for ln in section.splitlines() if ln.startswith("|")]
    assert rows == []
    assert "(none yet)" in section


def test_pure_modules_of_the_mmr_step_import_no_matplotlib():
    # rerank and metrics are arrays and lists; drawing belongs to `plots`
    import ast

    for name in ("rerank", "metrics"):
        tree = ast.parse((PACKAGE_DIR / f"{name}.py").read_text(encoding="utf-8"))
        imported = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported += [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.append(node.module)
        assert not [m for m in imported if m.split(".")[0] == "matplotlib"], name


def test_plots_is_io_layer_and_may_not_import_data_or_explore():
    assert (
        check_source("plots", "import matplotlib\nfrom movie_recommender.metrics import Metrics\n")
        == []
    )
    assert check_source("plots", "from movie_recommender.data import load_dataset\n") != []
    assert check_source("plots", "from movie_recommender import explore\n") != []
    assert check_source("explore", "from movie_recommender import plots\n") == []
    assert check_source("metrics", "from movie_recommender import plots\n") != []

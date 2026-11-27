"""Import-layer checker for docs/architecture.md principles 1 and 2.

A pure function over source text: it parses with `ast` and never executes the
module. The layer table below must match the "Modules" lines in
docs/architecture.md (a test compares them).
"""

import ast

PACKAGE = "movie_recommender"

LAYERS: dict[str, tuple[str, ...]] = {
    "config": ("config",),
    "pure": ("split", "metrics", "baseline", "rerank", "model", "stats"),
    "io": ("data", "train", "coldstart", "explore"),
}

# Project layers a module of each layer may import.
ALLOWED_PROJECT = {
    "config": set(),
    "pure": {"config", "pure"},
    "io": {"config", "pure"},
}

# Recorded exceptions (docs/architecture.md): (importing module, imported module).
ALLOWED_EXCEPTIONS = {("explore", "data")}

# Top-level packages that the pure layer never imports (config owns paths, io does I/O).
FORBIDDEN_EXTERNAL = {
    "os",
    "pathlib",
    "shutil",
    "requests",
    "urllib",
    "sentence_transformers",
    "huggingface_hub",
}
FORBIDDEN_TORCH_ATTRS = {"save", "load"}


def layer_of(module: str) -> str | None:
    for layer, names in LAYERS.items():
        if module in names:
            return layer
    return None


def _project_targets(node: ast.AST) -> list[str]:
    """Project modules named by an import node (first component after the package)."""
    if isinstance(node, ast.Import):
        targets = []
        for alias in node.names:
            parts = alias.name.split(".")
            if parts[0] == PACKAGE and len(parts) > 1:
                targets.append(parts[1])
        return targets
    if isinstance(node, ast.ImportFrom):
        parts = node.module.split(".") if node.module else []
        if node.level == 0 and parts[:1] == [PACKAGE]:
            parts = parts[1:]
        elif node.level == 0:
            return []
        if parts:
            return [parts[0]]
        return [alias.name for alias in node.names]
    return []


def check_source(module: str, source: str) -> list[str]:
    """Return the violations of the layer rules in `source`, the code of `module`."""
    layer = layer_of(module)
    if layer is None:
        return [f"{module}: not in the layer table"]
    violations = []
    tree = ast.parse(source)
    torch_aliases: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "torch":
                    torch_aliases.add(alias.asname or "torch")
        for target in _project_targets(node):
            target_layer = layer_of(target)
            if (
                target_layer is not None
                and target_layer not in ALLOWED_PROJECT[layer]
                and (module, target) not in ALLOWED_EXCEPTIONS
            ):
                violations.append(f"{module} ({layer}) imports {target} ({target_layer})")
        if layer == "pure":
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module]
                if node.module == "torch":
                    for alias in node.names:
                        if alias.name in FORBIDDEN_TORCH_ATTRS:
                            violations.append(f"{module} ({layer}) imports torch.{alias.name}")
            for name in names:
                if name.split(".")[0] in FORBIDDEN_EXTERNAL:
                    violations.append(f"{module} ({layer}) imports {name}")
    if layer == "pure":
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Attribute)
                and isinstance(node.value, ast.Name)
                and node.value.id in torch_aliases
                and node.attr in FORBIDDEN_TORCH_ATTRS
            ):
                violations.append(f"{module} ({layer}) uses torch.{node.attr}")
    return violations

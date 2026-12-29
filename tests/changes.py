"""
Every line that is different from the original, in the folder `changes`. To write it
again: python tests/changes.py
"""

import ast
import difflib
from pathlib import Path

ROOT = Path(__file__).parent.parent
ORIGINAL = ROOT / "tests" / "original"
STRATEGIES = {"thea": "thea", "argos": "argos", "faticanti": "faticanti2020"}
"""The name of each one here, and there"""
INSTANT = [f"{name}_instant" for name in STRATEGIES]
"""The ones without any change in the code of the original"""


def strategy_of(name: str) -> str:
    return STRATEGIES[name.removesuffix("_instant")]


def changes_of(name: str) -> str:
    ours = (ROOT / "algorithms" / f"{name}.py").read_text()
    # The note about where it comes from isn't code
    ours = ours[ours.index("# Importing EdgeSimPy components") :]
    functions = {
        node.name for node in ast.parse(ours).body if isinstance(node, ast.FunctionDef)
    }
    strategy = ORIGINAL / "strategies" / f"{strategy_of(name)}.py"
    helpers = (ORIGINAL / "helper_methods.py").read_text()
    # The original imports them from the other file
    used = [
        ast.get_source_segment(helpers, node)
        for node in ast.parse(helpers).body
        if isinstance(node, ast.FunctionDef) and node.name in functions
    ]
    parts = [strategy.read_text().rstrip(), "# Helper methods", *used]
    theirs = "\n\n\n".join(parts) + "\n"
    return "".join(
        difflib.unified_diff(
            theirs.splitlines(keepends=True),
            ours.splitlines(keepends=True),
            f"original/{strategy.name} and its helper methods",
            f"algorithms/{name}.py",
        )
    )


if __name__ == "__main__":
    for name in [*STRATEGIES, *INSTANT]:
        (ROOT / "changes" / f"{name}.diff").write_text(changes_of(name))

"""Regression test: no unexpanded "~" paths in scripts.

Python and Node do not expand "~" in a path string by themselves, so
Path("~/x") or open("~/x") points at a relative directory literally named "~".
This test parses every tracked .py file (no imports, no model loading) and every
.js file, and fails on a "~" string that is not passed through expanduser /
os.homedir(). It also checks the specific variables found in the 2026-12-07
pre-push review.

Run: python3 -m pytest tests/test_home_paths.py   (or: python3 tests/test_home_paths.py)
"""
import ast
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def tracked(suffix):
    out = subprocess.run(["git", "-C", str(ROOT), "ls-files", f"*{suffix}"],
                         capture_output=True, text=True, check=True).stdout
    return [ROOT / p for p in out.splitlines() if p]


def _is_expanded(node, parents):
    """True if the "~" constant ends up inside an expanduser()/replace() call."""
    child = node
    for parent in parents:
        if isinstance(parent, ast.Call):
            f = parent.func
            name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
            if name in ("expanduser", "replace"):
                return True
            # Path("~/x").expanduser(): the Path(...) call is the receiver of .expanduser
        if isinstance(parent, ast.Attribute) and parent.attr == "expanduser" and parent.value is child:
            return True
        if isinstance(parent, ast.keyword) and parent.arg == "help":
            return True
        child = parent
    return False


def unexpanded_python():
    bad = []
    for path in tracked(".py"):
        if path == Path(__file__).resolve():
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except (SyntaxError, UnicodeDecodeError):
            continue
        parents = {}
        for p in ast.walk(tree):
            for c in ast.iter_child_nodes(p):
                parents[c] = p
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and \
                    (node.value == "~" or node.value.startswith("~/")):
                chain, cur = [], node
                while cur in parents:
                    cur = parents[cur]
                    chain.append(cur)
                if not _is_expanded(node, chain):
                    bad.append(f"{path.relative_to(ROOT)}:{node.lineno}: {node.value[:60]!r}")
    return bad


def unexpanded_js():
    bad = []
    for path in tracked(".js"):
        for i, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if re.search(r"""["'`]~/""", line) and "homedir()" not in line:
                bad.append(f"{path.relative_to(ROOT)}:{i}: {line.strip()[:80]}")
    return bad


def _assignment_value(rel, name):
    """Evaluate a simple top-level assignment (Path/os expressions only) without importing the module."""
    path = ROOT / rel
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            expr = ast.Expression(node.value)
            return eval(compile(expr, str(path), "eval"),
                        {"Path": Path, "os": os, "__file__": str(path), "__builtins__": {}})
    raise AssertionError(f"{name} not found in {rel}")


def test_no_unexpanded_tilde_in_python():
    bad = unexpanded_python()
    assert not bad, "unexpanded ~ paths:\n" + "\n".join(bad)


def test_no_unexpanded_tilde_in_js():
    bad = unexpanded_js()
    assert not bad, "unexpanded ~ paths:\n" + "\n".join(bad)


def test_review_cases_resolve():
    # run_base_sc06.py reads scenarios/scenario_06.md from FV at import time.
    fv = _assignment_value("run_base_sc06.py", "FV")
    assert Path(fv).is_absolute() and (Path(fv) / "scenarios/scenario_06.md").exists()
    fv2 = _assignment_value("run_lora_sc06.py", "FV")
    assert Path(fv2).is_absolute() and (Path(fv2) / "scenarios/scenario_06.md").exists()
    # These point outside the repo; they must at least be absolute (expanded).
    assert Path(_assignment_value("query_server.py", "VAULT_ROOT")).is_absolute()
    assert Path(_assignment_value("ideaprobe_curate.py", "DEFAULT_OUTPUT_DIR")).is_absolute()


if __name__ == "__main__":
    failures = 0
    for fn in (test_no_unexpanded_tilde_in_python, test_no_unexpanded_tilde_in_js, test_review_cases_resolve):
        try:
            fn()
            print("PASS", fn.__name__)
        except Exception as e:  # noqa: BLE001
            failures += 1
            print("FAIL", fn.__name__, "\n", e)
    sys.exit(1 if failures else 0)

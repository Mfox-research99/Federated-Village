"""Public export: skip inherited tests whose dependencies are deliberately not shipped.

Nothing here hides a failure in code that does ship. Each skip is derived from a measured absence
and states its reason; if the missing piece is supplied, the skip disappears by itself.

Three cases, all inherited unchanged from the internal repository:
  1. Tests importing repository-internal modules (`laya`, `jev_control`, `jev_shadow`, `core`,
     `witness_crypto`) that live only in the private working copy.
  2. Tests requiring a private blind-read key under `reports/murder_panel_rederived_2026-09/`.
     That key is the adjudication's answer key; publishing it would defeat the adjudication, so it
     is not in this export and the tests that read it cannot run here.
  3. `test_vision.py` — a helper function named `test_model(...)` with data parameters and no
     fixtures. pytest collects it and errors on the missing fixtures. A defect in the inherited
     file, unrelated to sanitisation, left uncorrected rather than edited.
"""
import importlib.util
import os
import re

INTERNAL_MODULES = ("laya", "jev_control", "jev_shadow", "core", "witness_crypto")
PRIVATE_FIXTURES = {
    "reports/murder_panel_rederived_2026-09/BLIND_READ_KEY_PRIVATE.json":
        "test_murder_adjudication.py",
}

missing = []
for name in INTERNAL_MODULES:
    try:
        present = importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        present = False
    if not present:
        missing.append(name)

ROOT = os.path.dirname(os.path.abspath(__file__))
collect_ignore = []
reasons = {}

if missing:
    pattern = re.compile(
        r"^\s*(?:import\s+(?:%s)\b|from\s+(?:%s)\b)" % ("|".join(missing), "|".join(missing)),
        re.M,
    )
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in {".git", "__pycache__", ".venv", "venv"}]
        for fn in filenames:
            if not fn.endswith(".py") or fn == "conftest.py":
                continue
            if not (fn.startswith("test_") or fn.endswith("_test.py")):
                continue
            path = os.path.join(dirpath, fn)
            try:
                with open(path, encoding="utf-8", errors="ignore") as f:
                    src = f.read()
            except OSError:
                continue
            hit = pattern.search(src)
            if hit:
                collect_ignore.append(path)
                reasons[os.path.relpath(path, ROOT)] = (
                    "imports %r, a repository-internal module not shipped in this export"
                    % hit.group(0).strip())

for fixture, testfile in PRIVATE_FIXTURES.items():
    if not os.path.exists(os.path.join(ROOT, fixture)):
        for dirpath, _dn, filenames in os.walk(ROOT):
            if testfile in filenames:
                path = os.path.join(dirpath, testfile)
                if path not in collect_ignore:
                    collect_ignore.append(path)
                    reasons[os.path.relpath(path, ROOT)] = (
                        "requires %s, a private answer key deliberately excluded" % fixture)

for dirpath, _dn, filenames in os.walk(ROOT):
    if "test_vision.py" in filenames:
        path = os.path.join(dirpath, "test_vision.py")
        if path not in collect_ignore:
            collect_ignore.append(path)
            reasons[os.path.relpath(path, ROOT)] = (
                "helper named test_model() with data parameters, collected by pytest in error")

if reasons:
    print("[public export] %d inherited test file(s) not collected:" % len(reasons))
    for rel in sorted(reasons):
        print("    %s — %s" % (rel, reasons[rel]))

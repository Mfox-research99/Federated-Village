"""Laya builders check every passage against its stored hash before any download.

Origin (Codex review 2026-12-07): when the passages were briefly replaced by a
removal notice, build_items*.py would have tokenised the notice as a passage.
"""
import hashlib
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LAYA = ROOT / "experiments" / "laya_pilot"
sys.path.insert(0, str(LAYA))
from data_guard import MissingSourceText, require_text  # noqa: E402

STUBS = {
    "torch/__init__.py": "",
    "transformers/__init__.py": "class AutoTokenizer:\n    @staticmethod\n    def from_pretrained(*a, **k): raise SystemExit('TOKENIZER LOADED')\n",
    "huggingface_hub/__init__.py": "def snapshot_download(*a, **k): raise SystemExit('DOWNLOAD ATTEMPTED')\n",
    "laya/__init__.py": "",
    "laya/agent.py": "def _fix_tokenizer_config(*a, **k): pass\n",
    "laya/common.py": "def build_sequence(*a, **k): pass\ndef render_options(*a, **k): pass\nQTYPES = {}\n",
}


@pytest.mark.parametrize("builder", ["build_items.py", "build_items_synth.py"])
def test_builder_checks_shipped_passages_before_download(tmp_path, builder):
    """Shipped passages match their hashes, so the guard passes and the run reaches
    the (stubbed) model download; a corrupted passage would stop it first."""
    for rel, src in STUBS.items():
        f = tmp_path / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(src)
    env = dict(os.environ, PYTHONPATH=str(tmp_path))
    r = subprocess.run([sys.executable, str(LAYA / "train" / builder)],
                       capture_output=True, text=True, env=env, cwd=tmp_path)
    out = r.stdout + r.stderr
    assert "DOWNLOAD ATTEMPTED" in out and "MissingSourceText" not in out, out[-800:]


def test_guard_accepts_real_text_and_rejects_bad():
    good = "Call me Ishmael."
    row = {"passage": good, "passage_sha256": hashlib.sha256(good.encode()).hexdigest()}
    assert require_text([row]) == [row]
    for bad in ({**row, "passage": "<removed: Project Gutenberg text; see SOURCES.md to rebuild>"},
                {**row, "passage": "Call me Ahab."},
                {"passage_sha256": row["passage_sha256"]},
                {"passage": good}):  # text with no hash to check it against
        with pytest.raises(MissingSourceText):
            require_text([bad])


@pytest.mark.parametrize("builder,datafile", [("build_items.py", "run1_verified.jsonl"),
                                              ("build_items_synth.py", "synthetic_cases.jsonl")])
def test_builder_stops_on_corrupted_passage(tmp_path, builder, datafile):
    """A passage that no longer matches its hash must stop the run before download."""
    import json
    import shutil
    stubs = tmp_path / "stubs"
    for rel, src in STUBS.items():
        f = stubs / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(src)
    copy = tmp_path / "laya_pilot"
    shutil.copytree(LAYA, copy, ignore=shutil.ignore_patterns("*.jsonl"))
    (copy / "data").mkdir(exist_ok=True)
    rows = [json.loads(l) for l in open(LAYA / "data" / datafile)]
    rows[0]["passage"] = rows[0]["passage"] + " (altered)"
    (copy / "data" / datafile).write_text("".join(json.dumps(r) + "\n" for r in rows))
    env = dict(os.environ, PYTHONPATH=str(stubs))
    r = subprocess.run([sys.executable, str(copy / "train" / builder)],
                       capture_output=True, text=True, env=env, cwd=tmp_path)
    out = r.stdout + r.stderr
    assert r.returncode != 0
    assert "MissingSourceText" in out and "DOWNLOAD ATTEMPTED" not in out, out[-800:]

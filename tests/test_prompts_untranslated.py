"""Guard: nothing translated may live under prompts/, and nothing outside
prompts/ may be loaded as a prompt.

Every run and result in this project used English prompts. A prompt is both
code and prose: a translated one is a different, untested experiment.

Two properties, two kinds of test:

1. Storage. query.py / query_server.py inject every prompts/The_*.md, so a
   translated sibling such as The_Witness.zh-CN.md would be loaded silently.
   No file under prompts/ may be named like a translation or carry more than a
   quoted term or two of CJK text. Files are read fail-closed: a file that is
   not valid UTF-8 (UTF-16, GB18030, ...) is an offender, because it cannot be
   checked, not a pass.

2. Loading. config.py takes VILLAGE_SOUL_FILE / VILLAGE_WARDEN_FILE from the
   environment. A value that resolves outside prompts/ (../docs/zh-CN/reading/
   Soul.zh-CN.md, an absolute path, a symlink out) must stop the import with an
   error, not load. Reading translations live in docs/zh-CN/reading/, which is
   exactly what this keeps from ever running.

Run (no pytest needed): python3 -m unittest tests.test_prompts_untranslated -v
"""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "prompts"

# CJK unified ideographs incl. Ext A and Ext B-H (astral), compatibility
# ideographs, kana, hangul.
CJK = re.compile(
    "[㐀-䶿一-鿿豈-﫿぀-ヿ가-힯"
    "\U00020000-\U0003FFFF]"
)
NAME_MARKERS = re.compile(r"(?i)(^|[._\-/])(zh|zh-cn|zh_cn|zh-hans|zh-hant|cn|ja|ko)([._\-/]|$)")
MAX_CJK_CHARS = 20  # a quoted term or two is fine; a translated paragraph is not

# Escape hatch for a legitimate English prompt that must quote more CJK than
# the threshold allows. Path relative to prompts/ -> reason. Never raise the
# threshold instead.
ALLOW = {}


def offenders(prompts_dir: Path):
    """Return (path, reason) for every file under prompts_dir that looks translated
    or cannot be checked."""
    found = []
    for p in sorted(prompts_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(prompts_dir).as_posix()
        if rel in ALLOW:
            continue
        if NAME_MARKERS.search(rel):
            found.append((rel, "translation marker in path"))
            continue
        data = p.read_bytes()
        if b"\x00" in data or data[:2] in (b"\xff\xfe", b"\xfe\xff"):
            found.append((rel, "UTF-16/NUL bytes: not a UTF-8 prompt"))
            continue
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            found.append((rel, "not valid UTF-8: cannot be checked"))
            continue
        n = len(CJK.findall(text))
        if n > MAX_CJK_CHARS:
            found.append((rel, f"{n} CJK characters"))
    return found


def _import_config(env_overrides):
    env = {k: v for k, v in os.environ.items()
           if k not in ("VILLAGE_SOUL_FILE", "VILLAGE_WARDEN_FILE")}
    env.update(env_overrides)
    return subprocess.run(
        [sys.executable, "-c", "import config; print(config.SOUL_FILE); print(config.WARDEN_FILE)"],
        cwd=ROOT, env=env, capture_output=True, text=True)


ZH = "见证者不做决定。见证者报告这条路的真实重量，以及随之而来的寂静。" * 2


class StorageGuard(unittest.TestCase):
    def test_real_prompts_dir_is_clean(self):
        self.assertTrue(PROMPTS.is_dir(), f"missing {PROMPTS}")
        self.assertEqual(offenders(PROMPTS), [])

    def test_controls(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            # must pass: English prompt quoting one CJK term
            (d / "The_Ethicist.md").write_text("- **Ren / 仁** (Confucian): benevolence\n", encoding="utf-8")
            self.assertEqual(offenders(d), [], "single quoted term must be allowed")
            # must fail: translated sibling (name)
            (d / "The_Witness.zh-CN.md").write_text("The Witness\n", encoding="utf-8")
            # must fail: translation in a subfolder (name)
            (d / "reading-zh-CN").mkdir()
            (d / "reading-zh-CN" / "Soul.md").write_text("Soul\n", encoding="utf-8")
            # must fail: Chinese body under an innocent name (content)
            (d / "Soul_alt.md").write_text(ZH, encoding="utf-8")
            hit = {p for p, _ in offenders(d)}
            self.assertEqual(hit, {"The_Witness.zh-CN.md", "reading-zh-CN/Soul.md", "Soul_alt.md"})

    def test_athena_misses_now_caught(self):
        # Athena's review 2026-12-09: four trees the first version passed.
        cases = {
            "a_utf16le.md": ZH.encode("utf-16-le"),
            "b_utf16bom.md": ZH.encode("utf-16"),
            "c_gb18030.md": ZH.encode("gb18030"),
            "d_extB.md": ("".join(chr(0x20000 + i) for i in range(36))).encode("utf-8"),
        }
        for name, data in cases.items():
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                (Path(d) / name).write_bytes(data)
                self.assertEqual([p for p, _ in offenders(Path(d))], [name])


class LoadGuard(unittest.TestCase):
    def test_default_and_named_prompts_load(self):
        for env in ({}, {"VILLAGE_SOUL_FILE": "Soul.md",
                         "VILLAGE_WARDEN_FILE": "The_Verification_Warden.md"}):
            with self.subTest(env=env):
                r = _import_config(env)
                self.assertEqual(r.returncode, 0, r.stderr)

    def test_values_outside_prompts_refused(self):
        for var in ("VILLAGE_SOUL_FILE", "VILLAGE_WARDEN_FILE"):
            for value in ("../README.md",
                          "../docs/zh-CN/reading/Soul.zh-CN.md",
                          str(ROOT / "README.md"),
                          "/tmp/elsewhere/Soul.zh-CN.md"):
                with self.subTest(var=var, value=value):
                    r = _import_config({var: value})
                    self.assertNotEqual(r.returncode, 0, f"{var}={value} was accepted:\n{r.stdout}")
                    self.assertIn("outside prompts/", r.stderr)


if __name__ == "__main__":
    unittest.main()

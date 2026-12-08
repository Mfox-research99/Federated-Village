"""Refuse to build training items from passages that are not really there.

Every loader that turns passages into model inputs calls require_text() first,
so a missing, placeholder or altered passage (one that no longer matches its
stored SHA-256) stops the run instead of silently becoming training data.
"""
import hashlib
import json

REMOVED_PREFIX = "<removed:"


class MissingSourceText(ValueError):
    pass


def require_text(rows, text_field="passage", sha_field="passage_sha256", where="data"):
    """Raise MissingSourceText unless every row holds real text matching its hash."""
    bad = []
    for i, r in enumerate(rows):
        t = r.get(text_field)
        if not isinstance(t, str) or not t or t.startswith(REMOVED_PREFIX):
            bad.append((i, "text missing or removed"))
        elif sha_field not in r:
            bad.append((i, "no " + sha_field + " to check the text against"))
        elif hashlib.sha256(t.encode("utf-8")).hexdigest() != r[sha_field]:
            bad.append((i, "text does not match " + sha_field))
    if bad:
        i, why = bad[0]
        raise MissingSourceText(
            f"{where}: {len(bad)} of {len(rows)} rows unusable (first: row {i}, {why}). "
            "See experiments/laya_pilot/data/SOURCES.md.")
    return rows


def load_jsonl_with_text(path, **kw):
    rows = [json.loads(line) for line in open(path) if line.strip()]
    return require_text(rows, where=str(path), **kw)

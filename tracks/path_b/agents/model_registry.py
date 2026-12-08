"""
agents/model_registry.py — learned reasoning registry

WHY THIS EXISTS
---------------
On 2026-09-18, SIX models in one day turned out to be reasoning models that a
hardcoded name-fragment list did not know about:

    gemini-2.5-pro   14/15 synthesis parse failures in the b2 corpus
    hermes-4         (passed anyway, at 800 tokens)
    glm-5.2          12/12 truncations in preflight
    minimax-m3       10,713 chars of reasoning, starved at 2000
    longcat-2.0      10,011 chars of reasoning, starved at 2000
    hy3              starved 2/2 cells before the run was killed

A name list can only encode what you already know. Every genuinely new model
defaults to "not reasoning" and then starves SILENTLY — emitting empty or stub
content with finish_reason=length, which downstream code parses as a real result.
That is the failure that faked a PASS in TruthMem.

This registry replaces the guess with a record. The response itself reports whether
a thinking pass happened (`reasoning` / `reasoning_content`), so first contact with
an unknown model MEASURES it and every later call is right without anyone editing a
tuple.

THE ASYMMETRY THAT SETS THE DEFAULT
-----------------------------------
Starving a reasoning model is SILENT and corrupts data.
Over-budgeting a non-reasoning model costs a fraction of a cent and corrupts nothing.

So an UNKNOWN model is treated as reasoning until observed otherwise. Fail safe,
not fail cheap. Mike's standing rule (2026-07-26): "never lower it to save tokens —
the cost is real-but-small, the silent-null is expensive."
"""

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

REGISTRY_PATH = Path(__file__).resolve().parent.parent / "model_registry.json"

# Calls with zero reasoning emitted before a model is downgraded to non-reasoning.
# One quiet call is not evidence: a reasoning model can answer a trivial prompt
# without visible deliberation.
DOWNGRADE_AFTER_CLEAN_CALLS = 3

SCHEMA_VERSION = 1


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_registry() -> dict:
    if not REGISTRY_PATH.exists():
        return {"_schema": SCHEMA_VERSION, "models": {}}
    try:
        d = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        # A corrupt registry must never break a run. Start clean; the next
        # observations rebuild it.
        return {"_schema": SCHEMA_VERSION, "models": {}}
    d.setdefault("models", {})
    return d


def _atomic_write(data: dict) -> None:
    """Write via temp+rename. Several preflight runs execute concurrently, and a
    half-written registry read by another process would be worse than a lost update."""
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(REGISTRY_PATH.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, sort_keys=True)
        os.replace(tmp, REGISTRY_PATH)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def record_observation(model: str, emitted_reasoning: bool, reasoning_chars: int = 0,
                       finish_reason: str = None, starved: bool = False) -> dict:
    """Record one call's evidence. Never raises — telemetry must not break a run."""
    try:
        reg = load_registry()
        m = reg["models"].setdefault(model, {
            "reasoning": None, "confidence": "unknown",
            "calls_observed": 0, "calls_emitting_reasoning": 0,
            "max_reasoning_chars": 0, "starved_count": 0,
            "first_seen": _now(),
        })
        m["calls_observed"] += 1
        if emitted_reasoning:
            m["calls_emitting_reasoning"] += 1
            m["max_reasoning_chars"] = max(m.get("max_reasoning_chars", 0),
                                           int(reasoning_chars or 0))
        if starved:
            m["starved_count"] = m.get("starved_count", 0) + 1
        m["last_finish_reason"] = finish_reason
        m["last_updated"] = _now()

        # A single observed thinking pass is PROOF of a reasoning model and is never
        # revoked by later quiet calls — the capability was demonstrated.
        if m["calls_emitting_reasoning"] > 0:
            m["reasoning"] = True
            m["confidence"] = "observed"
        elif m["calls_observed"] >= DOWNGRADE_AFTER_CLEAN_CALLS:
            m["reasoning"] = False
            m["confidence"] = "observed"
        else:
            m["reasoning"] = None
            m["confidence"] = "insufficient_evidence"
        _atomic_write(reg)
        return m
    except Exception:
        return {}


def lookup(model: str):
    """Return (reasoning_or_None, confidence). None means not yet determined."""
    m = load_registry()["models"].get(model)
    if not m:
        return None, "unknown"
    return m.get("reasoning"), m.get("confidence", "unknown")


def seed(model: str, reasoning: bool, note: str = "") -> None:
    """Seed a known result without a live call. Marked 'seeded', not 'observed',
    so a reader can tell asserted facts from measured ones."""
    reg = load_registry()
    m = reg["models"].setdefault(model, {"calls_observed": 0,
                                         "calls_emitting_reasoning": 0,
                                         "max_reasoning_chars": 0,
                                         "starved_count": 0,
                                         "first_seen": _now()})
    m.update({"reasoning": bool(reasoning), "confidence": "seeded",
              "note": note, "last_updated": _now()})
    _atomic_write(reg)


def summary() -> str:
    reg = load_registry()
    rows = sorted(reg["models"].items())
    if not rows:
        return "registry empty"
    out = [f"{'model':34s} {'reasoning':>9s} {'confidence':>20s} "
           f"{'calls':>6s} {'w/reason':>9s} {'starved':>8s}"]
    out.append("-" * 92)
    for mid, m in rows:
        out.append(f"{mid:34s} {str(m.get('reasoning')):>9s} "
                   f"{m.get('confidence',''):>20s} {m.get('calls_observed',0):6d} "
                   f"{m.get('calls_emitting_reasoning',0):9d} {m.get('starved_count',0):8d}")
    return "\n".join(out)


if __name__ == "__main__":
    print(summary())

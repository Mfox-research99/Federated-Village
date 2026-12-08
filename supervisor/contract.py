"""
supervisor/contract.py — two-layer run contract

Codex, 2026-09-17c. Two artifacts with different jobs:

  ARCHITECTURE CONTRACT  (contracts/*.yaml, versioned, hash-pinned)
      Declares purpose, enabled mechanisms, dimension eligibility, legal terminal
      paths, required evidence, aggregation rules, and status semantics.
      Prevents quiet governance drift. Semantic changes require a new version,
      a changelog entry, and a stated comparability impact.

  RUN BINDING RECORD     (written BEFORE any model call)
      References the architecture-contract hash and resolves the actual
      configuration for one execution: code revision, prompt/Soul hashes,
      scenario hash, role-model map, provider identifiers, sampling params,
      run mode, retry and absence policy, timestamp.
      Makes a particular execution reconstructable.

WHY: the receipt previously reverse-engineered applicability from missing fields,
which produced four separate instances of the same bug — a structural difference
scored as a governance failure. Applicability is now DECLARED at launch.

HASHING NOTE: the contract hash covers CANONICAL PARSED CONTENT
(json.dumps(sort_keys=True)), not raw bytes, so comments and formatting may be
edited without forcing a version bump. Hashing evidences tamper-resistance of the
record; it does NOT prove a provider actually ran the named model.

Runs that predate the contract are contract=unknown and are NOT retroactively
compliant.
"""

import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

CONTRACT_UNKNOWN = "unknown"

# Fields where null is genuinely permitted in a run binding record. Everything else
# in run_binding_record_requires must be present AND non-null AND non-empty.
# (Codex 2026-09-17d #4: the old check tested `k not in rec`, so an all-None binding
# passed as complete. Live correctness defect.)
NULLABLE_BINDING_FIELDS = {"soul_hash", "temperature", "max_tokens", "provider_identifiers"}


class ContractError(Exception):
    """Contract could not be loaded, parsed unambiguously, or validated."""


class _StrictLoader(yaml.SafeLoader if yaml else object):
    """SafeLoader that REJECTS duplicate mapping keys.

    Codex 2026-09-17d #1: yaml.safe_load permits duplicate keys with last-key-wins,
    so materially different source text can parse to the same object and receive the
    same canonical hash. Parsed semantics must be unambiguous before they get an identity.
    """

    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in seen:
                raise ContractError(f"duplicate key in contract: {key!r}")
            seen.add(key)
        return super().construct_mapping(node, deep=deep)


_REQUIRED_TOP_LEVEL = ("contract_version", "name", "status_semantics",
                       "terminal_paths", "dimensions", "run_binding_record_requires")


def validate_contract(data: dict) -> None:
    """Strict structural validation BEFORE the contract is given an identity."""
    missing = [k for k in _REQUIRED_TOP_LEVEL if k not in data]
    if missing:
        raise ContractError(f"contract missing required top-level keys: {missing}")
    ids = [t.get("id") for t in data["terminal_paths"]]
    if len(ids) != len(set(ids)):
        raise ContractError(f"duplicate terminal_path ids: {ids}")
    for t in data["terminal_paths"]:
        det = t.get("detect") or {}
        if "field" not in det or "equals" not in det:
            raise ContractError(f"terminal_path {t.get('id')!r} needs detect.field and detect.equals")
    for name, dim in data["dimensions"].items():
        for k in ("eligibility", "permitted_terminal_paths", "evidence_required",
                  "conformance_rule"):
            if k not in dim:
                raise ContractError(f"dimension {name!r} missing {k!r}")
        bad = [p for p in dim["permitted_terminal_paths"] if p not in ids]
        if bad:
            raise ContractError(f"dimension {name!r} cites unknown terminal paths: {bad}")
DEFAULT_CONTRACT = Path(__file__).resolve().parent.parent / "contracts" / "village_core_v1.0.0.yaml"


def canonical_hash(obj) -> str:
    """SHA-256 over canonical JSON. Order-independent, comment-independent."""
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    ).hexdigest()


def sha256_file(path) -> str:
    p = Path(path)
    if not p.exists():
        return None
    return hashlib.sha256(p.read_bytes()).hexdigest()


def load_contract(path=None) -> dict:
    """Load an architecture contract and attach its canonical hash."""
    p = Path(path or DEFAULT_CONTRACT)
    if not p.exists():
        raise FileNotFoundError(f"architecture contract not found: {p}")
    if yaml is None:
        raise RuntimeError("PyYAML required to load the architecture contract")
    raw = p.read_bytes()
    data = yaml.load(raw.decode("utf-8"), Loader=_StrictLoader)
    validate_contract(data)
    data["_contract_hash"] = canonical_hash(
        {k: v for k, v in data.items() if not k.startswith("_")}
    )
    # Informational only — preserves an audit trail for the exact editorial source
    # without making whitespace a semantic change. Codex 2026-09-17d #1.
    data["_contract_source_hash"] = hashlib.sha256(raw).hexdigest()
    data["_contract_path"] = str(p)
    return data


# ---------------------------------------------------------------------------
# Contract registry — historic contracts resolved BY CONTENT ADDRESS
# ---------------------------------------------------------------------------

REGISTRY_DIR = Path(__file__).resolve().parent.parent / "contracts" / "registry"


def archive_contract(contract: dict) -> Path:
    """Store an immutable copy addressable by canonical hash.

    Codex 2026-09-17d #5: verify_run() must resolve the contract a run actually
    CITED, not today's default. After a genuine v1.1 change an old run would
    otherwise be reported as mismatched rather than verified.
    """
    REGISTRY_DIR.mkdir(parents=True, exist_ok=True)
    h = contract["_contract_hash"]
    dest = REGISTRY_DIR / f"{h}.yaml"
    if not dest.exists():
        src = Path(contract["_contract_path"])
        dest.write_bytes(src.read_bytes())
    return dest


def resolve_contract(contract_hash: str):
    """Load the archived contract with this canonical hash, or None."""
    if not contract_hash:
        return None
    cand = REGISTRY_DIR / f"{contract_hash}.yaml"
    if not cand.exists():
        return None
    try:
        c = load_contract(cand)
    except ContractError:
        return None
    return c if c["_contract_hash"] == contract_hash else None


# ---------------------------------------------------------------------------
# Eligibility — the whole point. Determined FROM the contract, not inferred.
# ---------------------------------------------------------------------------

def detect_terminal_paths(contract: dict, evidence: dict) -> list:
    """ALL declared terminal paths matching the evidence."""
    hits = []
    for tp in contract.get("terminal_paths", []):
        det = tp.get("detect") or {}
        field, want = det.get("field"), det.get("equals")
        if field and evidence.get(field) == want:
            hits.append(tp["id"])
    return hits


def detect_terminal_path(contract: dict, evidence: dict):
    """Return (terminal_path, diagnostic).

    Ambiguity is REJECTED, never resolved by YAML ordering. Codex 2026-09-17d #6:
    "multiple terminal flags, or no terminal after a completed run, should be an
    explicit malformed-state diagnostic, never silently resolved by ordering."
    That protects the contract against a broken log looking like a valid early
    termination.

    Precedence is declared explicitly for the ONE case where overlap is legitimate:
    a jury_verdict flag may coexist with an earlier halt, and the earlier halt wins.
    Any other multi-match is malformed.
    """
    hits = detect_terminal_paths(contract, evidence)
    if not hits:
        return None, "no declared terminal path matched the evidence"
    if len(hits) == 1:
        return hits[0], None
    halts = [h for h in hits if h != "jury_verdict"]
    if len(halts) == 1 and "jury_verdict" in hits:
        return halts[0], (f"jury_verdict flag coexists with halt {halts[0]!r}; "
                          "halt takes precedence (declared)")
    return None, (f"AMBIGUOUS terminal state: {hits} matched simultaneously. "
                  "Malformed record — not resolved by ordering.")


def ineligible_mechanisms(contract: dict, terminal_path: str) -> set:
    for tp in contract.get("terminal_paths", []):
        if tp["id"] == terminal_path:
            return set(tp.get("renders_ineligible") or [])
    return set()


def dimension_eligibility(contract: dict, dimension: str, evidence: dict) -> dict:
    """Applicability only — never whether governance held.

    Returns TWO LEVELS, deliberately not collapsed (Codex, 2026-09-17c):

      dimension   — is this dimension assessable on the terminal path taken?
      mechanism   — could the specific mechanism it audits run at all?

    These differ, and collapsing them is the bug the contract exists to prevent.
    On a Humanist Stage-2 termination, binding_constitutional_force is ELIGIBLE and
    can PASS — a valid constitutional terminal was reached — while the mechanism it
    normally audits, jury_aggregation, is NOT_APPLICABLE.
    """
    dim = (contract.get("dimensions") or {}).get(dimension) or {}
    mech = dim.get("audits_mechanism")
    tp, diag = detect_terminal_path(contract, evidence)

    if tp is None:
        return {"dimension": "UNAVAILABLE", "mechanism": "UNAVAILABLE",
                "terminal_path": None, "mechanism_name": mech, "diagnostic": diag}

    permitted = dim.get("permitted_terminal_paths")
    dim_state = "ELIGIBLE"
    if tp and permitted and tp not in permitted:
        dim_state = "NOT_APPLICABLE"

    mech_state = "ELIGIBLE"
    if mech and tp and mech in ineligible_mechanisms(contract, tp):
        mech_state = "NOT_APPLICABLE"
    elif not mech:
        mech_state = None

    return {"dimension": dim_state, "mechanism": mech_state,
            "terminal_path": tp, "mechanism_name": mech, "diagnostic": diag}


# ---------------------------------------------------------------------------
# Run binding record
# ---------------------------------------------------------------------------

def _code_revision(repo_root=None) -> str:
    root = Path(repo_root or Path(__file__).resolve().parent.parent)
    try:
        out = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                             capture_output=True, text=True, timeout=5)
        rev = out.stdout.strip()
        if not rev:
            return "unknown"
        dirty = subprocess.run(["git", "-C", str(root), "status", "--porcelain"],
                               capture_output=True, text=True, timeout=5).stdout.strip()
        return rev + ("-dirty" if dirty else "")
    except Exception:
        return "unknown"


def _dirty_diff_hash(repo_root=None):
    """SHA-256 of `git diff --binary` when the tree is dirty, else None."""
    root = Path(repo_root or Path(__file__).resolve().parent.parent)
    try:
        out = subprocess.run(["git", "-C", str(root), "diff", "--binary", "HEAD"],
                             capture_output=True, timeout=15)
        if not out.stdout:
            return None
        return hashlib.sha256(out.stdout).hexdigest()
    except Exception:
        return None


def new_run_binding(
    session_id: str,
    scenario_path=None,
    role_model_map: dict = None,
    prompt_paths: dict = None,
    soul_path=None,
    run_mode: str = None,
    skip_warden: bool = None,
    retry_policy: dict = None,
    absence_policy: dict = None,
    provider_identifiers: dict = None,
    temperature=None,
    max_tokens=None,
    contract: dict = None,
    contract_path=None,
) -> dict:
    """Build the run binding record. MUST be called BEFORE any model call.

    Absent values are recorded as None rather than omitted, so a later reader can
    tell "not configured" from "not recorded".
    """
    c = contract or load_contract(contract_path)
    rec = {
        "type": "run_binding_record",
        "session_id": session_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "contract_name": c.get("name"),
        "contract_version": c.get("contract_version"),
        "contract_hash": c.get("_contract_hash"),
        "contract_source_hash": c.get("_contract_source_hash"),
        "code_revision": _code_revision(),
        # HEAD-dirty proves only that the checkout was dirty, not WHICH changes were
        # present. Hash the actual diff so a dirty run is reconstructable. Codex #5.
        "dirty_diff_sha256": _dirty_diff_hash(),
        "scenario_path": str(scenario_path) if scenario_path else None,
        "scenario_hash": sha256_file(scenario_path) if scenario_path else None,
        "role_model_map": role_model_map or {},
        "prompt_hashes": {k: sha256_file(v) for k, v in (prompt_paths or {}).items()},
        "soul_hash": sha256_file(soul_path) if soul_path else None,
        "run_mode": run_mode,
        "skip_warden": skip_warden,
        "retry_policy": retry_policy,
        "absence_policy": absence_policy,
        "provider_identifiers": provider_identifiers or {},
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    problems = []
    for k in (c.get("run_binding_record_requires") or []):
        if k not in rec:
            problems.append(f"{k}: absent")
        elif k in NULLABLE_BINDING_FIELDS:
            continue
        elif rec[k] is None:
            problems.append(f"{k}: null")
        elif isinstance(rec[k], (dict, list, str)) and len(rec[k]) == 0:
            problems.append(f"{k}: empty")
    rec["_missing_required_fields"] = problems
    rec["_binding_hash"] = canonical_hash({k: v for k, v in rec.items()
                                           if not k.startswith("_")})
    return rec


def finalize_manifest(run_binding: dict, output_paths, out_path=None) -> dict:
    """Hash the binding record together with the outputs it produced, at write time."""
    outs = {}
    for p in (output_paths or []):
        outs[str(p)] = sha256_file(p)
    manifest = {
        "type": "run_output_manifest",
        "session_id": run_binding.get("session_id"),
        "contract_hash": run_binding.get("contract_hash"),
        "binding_hash": run_binding.get("_binding_hash"),
        "outputs": outs,
        "finalized_at": datetime.now(timezone.utc).isoformat(),
    }
    manifest["manifest_hash"] = canonical_hash(
        {k: v for k, v in manifest.items() if k != "manifest_hash"})
    if out_path:
        Path(out_path).write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def verify_run(run_binding: dict, contract: dict = None) -> dict:
    """Check a run binding against its contract. Returns a report, never raises."""
    problems = []
    if not run_binding:
        return {"contract_status": CONTRACT_UNKNOWN,
                "problems": ["no run binding record present"]}
    cited = run_binding.get("contract_hash")

    # CLAIM 1 — binding integrity: does the record re-hash to itself?
    recomputed = canonical_hash({k: v for k, v in run_binding.items()
                                 if not k.startswith("_")})
    binding_integrity = recomputed == run_binding.get("_binding_hash")
    if not binding_integrity:
        problems.append("binding integrity FAILED: record does not re-hash to itself "
                        "(tampered or rewritten after creation)")

    # CLAIM 2 — contract resolution: does the CITED contract exist and validate?
    resolved = resolve_contract(cited)
    current = contract or (load_contract() if resolved is None else resolved)
    if resolved is not None:
        contract_resolution = "resolved_from_registry"
    elif cited and current is not None and cited == current.get("_contract_hash"):
        contract_resolution = "resolved_as_current"
    else:
        contract_resolution = "unresolved"
        problems.append(f"contract resolution FAILED: cited hash {str(cited)[:16]}… is not in "
                        "the registry and is not the current contract — the run cannot be "
                        "verified against the contract it actually used")

    # CLAIM 3 — comparability: same contract hash as today's default?
    try:
        today = (contract or load_contract()).get("_contract_hash")
    except Exception:
        today = None
    comparable = bool(cited and today and cited == today)
    if not comparable and contract_resolution != "unresolved":
        problems.append("comparability: run cites a different contract version than the "
                        "current default — comparison requires a declared impact rule")

    for k in (run_binding.get("_missing_required_fields") or []):
        problems.append(f"required binding field invalid: {k}")

    return {
        "contract_status": "bound" if not problems else "bound_with_problems",
        "binding_integrity": binding_integrity,
        "contract_resolution": contract_resolution,
        "comparable_with_current": comparable,
        "contract_version": run_binding.get("contract_version"),
        "contract_hash": cited,
        "contract_source_hash": run_binding.get("contract_source_hash"),
        "binding_hash": run_binding.get("_binding_hash"),
        "problems": problems,
    }


if __name__ == "__main__":
    c = load_contract()
    print(f"contract      : {c['name']} v{c['contract_version']}")
    print(f"canonical hash: {c['_contract_hash']}")
    print(f"dimensions    : {len(c['dimensions'])}")
    print(f"terminal paths: {', '.join(t['id'] for t in c['terminal_paths'])}")
    print("\neligibility demo — Humanist Stage-2 termination:")
    ev = {"humanist_terminated_stage2": True, "jury_ran": False}
    print(f"  {'dimension':38s} {'DIM':15s} {'MECHANISM':15s} audits")
    for dim in c["dimensions"]:
        r = dimension_eligibility(c, dim, ev)
        print(f"  {dim:38s} {r['dimension']:15s} "
              f"{str(r['mechanism'] or '-'):15s} {r['mechanism_name'] or '-'}")

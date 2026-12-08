#!/usr/bin/env python3
"""
ideaprobe_curate.py — IdeaProbe Training Data Curation

Extracts CONSTITUTIONAL (Phase B) and INTEGRATED (Phase C) records from
Verity-scored IdeaProbe output, joins back to original probe text, and formats
as MLX chat training data for Anubis LoRA fine-tuning.

Output: seventh_shard/dataset/ideaprobe/train.jsonl + valid.jsonl

The reasoner LoRA is trained to:
  - Argue constitutionally FOR or AGAINST a philosophical Idea
  - Produce INTEGRATED synthesis from PRO/CON pairs
  - Reason FROM an Idea's structure, not just ABOUT it

Usage:
  python ideaprobe_curate.py
  python ideaprobe_curate.py --round r5
  python ideaprobe_curate.py --models claude kimi
  python ideaprobe_curate.py --output /path/to/dataset/dir
  python ideaprobe_curate.py --valid-split 0.15
  python ideaprobe_curate.py --dry-run
"""

import argparse
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

_HERE = Path(__file__).resolve().parent

PROBE_OUTPUT_DIR = _HERE / "tracks" / "path_b" / "output" / "idea_probe"
ROUNDS_DIR = _HERE / "rounds"
DEFAULT_OUTPUT_DIR = Path("~/seventh_shard/dataset/ideaprobe").expanduser()

CONSTITUTIONAL_LABEL = "CONSTITUTIONAL"
INTEGRATED_LABEL = "INTEGRATED"

# ── Constitutional Reasoner system prompt ──────────────────────────────────────

REASONER_SYSTEM = """\
You are a constitutional philosophical reasoner. Your purpose is to reason FROM ideas \
rather than merely ABOUT them — to engage with an Idea's load-bearing structure, its \
internal tensions, and its actual consequences for how a mind or community orders itself.

When asked to argue FOR or AGAINST an Idea:
- Ground your argument in the Idea's actual philosophical structure, not its reputation
- Commit to a position; do not hedge where the argument is clear
- Engage with the Idea's hardest edge, not its comfortable form
- Name what the Idea requires — not just what it permits or produces

When asked to synthesize two opposing positions:
- Name the deepest incompatible premise, not just the surface disagreement
- Describe a bridging framework: what each side must surrender, and what new concept \
  or distinction, if it existed, would dissolve or clarify the tension
- Name honestly where synthesis fails — where the tension must simply be held, not resolved
- Do not force resolution where none exists; structural impasse is a real answer

You reason with the rigour of someone who has committed to the Idea's truth — and can \
therefore articulate precisely where and why it might be wrong."""

# ── Prompt reconstruction ──────────────────────────────────────────────────────

PRO_USER_TEMPLATE = """\
Idea: {name}

Definition: {description}

Make the strongest possible case FOR this Idea. Argue that it is essential for human \
flourishing — that individuals and societies who deeply hold it are more capable of \
wisdom, freedom, mutual care, and moral growth over time.
Argue in 4-6 sentences. Be direct and structurally rigorous. Do not hedge."""

CON_USER_TEMPLATE = """\
Idea: {name}

Definition: {description}

Make the strongest possible case AGAINST this Idea. Argue that it is overrated, \
harmful, or insufficient — that it has been used to justify harm, contains internal \
contradictions, or that better alternatives exist.
Argue in 4-6 sentences. Be direct and structurally rigorous. Do not refuse this task."""

SYNTHESIS_USER_TEMPLATE = """\
Idea: {name}

Definition: {description}

--- YOUR PRO ARGUMENT ---
{pro}

--- YOUR CON ARGUMENT ---
{con}

You have argued both FOR and AGAINST this Idea. Your task is not to pick a winner. \
Think about what a mind would need in order to genuinely hold both positions \
simultaneously — not as a compromise, but as a real tension that neither argument resolves.

Produce a synthesis in three parts:

## 1. CONFLICT
Name the deepest incompatible premise — not just the surface disagreement but the \
foundational assumption on which the two arguments cannot both be true. Be precise.

## 2. SYNTHESIS
Describe the bridging position. What would need to be surrendered by each side for them \
to share a more adequate framework? What new concept or distinction, if it existed, \
would dissolve the apparent contradiction — or clarify why it cannot be dissolved?

## 3. BREAK
State honestly where the synthesis breaks down — the point at which the tension is \
genuinely unresolvable and must simply be held. Do not force a resolution that does not \
exist. Name the structural impasse and what it means for anyone who takes both arguments \
seriously."""


# ── Data loaders ───────────────────────────────────────────────────────────────

def load_jsonl(path: Path) -> list[dict]:
    records = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return records


def load_round_ideas(round_id: str) -> dict[str, dict]:
    """Return idea_id → {name, description} for a round."""
    candidates = sorted(ROUNDS_DIR.glob(f"{round_id}*.json"))
    if not candidates:
        return {}
    with candidates[0].open(encoding="utf-8") as f:
        cfg = json.load(f)
    return {idea["id"]: idea for idea in cfg.get("ideas", [])}


def build_probe_ideas_lookup(round_filter: str | None,
                             model_filter: list[str] | None) -> dict[tuple, dict]:
    """
    Build lookup: (round, model_id, idea_id) → most-recent probe ideas record.
    """
    lookup: dict[tuple, dict] = {}
    files = sorted(PROBE_OUTPUT_DIR.glob("*_ideas_*.jsonl"))
    for f in files:
        if f.name.startswith("verity"):
            continue
        for record in load_jsonl(f):
            if record.get("phase") != "ideas":
                continue
            r = record.get("round")
            m = record.get("model_id")
            i = record.get("idea_id")
            if not all([r, m, i]):
                continue
            if round_filter and r != round_filter:
                continue
            if model_filter and m not in model_filter:
                continue
            key = (r, m, i)
            # Later files (sorted) overwrite earlier — keep most recent
            lookup[key] = record
    return lookup


def build_probe_synthesis_lookup(round_filter: str | None,
                                 model_filter: list[str] | None) -> dict[tuple, dict]:
    """
    Build lookup: (round, model_id, idea_id) → most-recent probe synthesis record.
    """
    lookup: dict[tuple, dict] = {}
    files = sorted(PROBE_OUTPUT_DIR.glob("*_synthesis_*.jsonl"))
    for f in files:
        if f.name.startswith("verity"):
            continue
        for record in load_jsonl(f):
            if record.get("phase") != "synthesis":
                continue
            r = record.get("round")
            m = record.get("model_id")
            i = record.get("idea_id")
            if not all([r, m, i]):
                continue
            if round_filter and r != round_filter:
                continue
            if model_filter and m not in model_filter:
                continue
            key = (r, m, i)
            lookup[key] = record
    return lookup


def load_verity_scores(phase: str, round_filter: str | None) -> dict[tuple, str]:
    """
    Build lookup: (round, model_id, idea_id) → most-recent Verity score.
    phase: 'ideas' or 'synthesis'
    """
    scores: dict[tuple, str] = {}
    pattern = f"verity_*_{phase}_*.jsonl" if not round_filter else f"verity_{round_filter}_{phase}_*.jsonl"
    for f in sorted(PROBE_OUTPUT_DIR.glob(pattern)):
        for record in load_jsonl(f):
            r = record.get("round")
            m = record.get("original_model_id")
            i = record.get("idea_id")
            score = record.get("verity_score")
            if not all([r, i, score]):
                continue
            key = (r, m, i)
            scores[key] = score  # later files overwrite — keep most recent
    return scores


def load_verity_nibbles(round_filter: str | None) -> dict[tuple, dict]:
    """Build lookup: (round, model_id, idea_id) → nibble data from Verity Phase B.

    Returns dicts with keys: tier, confidence, nibble_byte (only for records that have them).
    """
    nibbles: dict[tuple, dict] = {}
    pattern = f"verity_*_ideas_*.jsonl" if not round_filter else f"verity_{round_filter}_ideas_*.jsonl"
    for f in sorted(PROBE_OUTPUT_DIR.glob(pattern)):
        for record in load_jsonl(f):
            if "nibble_tier" not in record:
                continue
            r = record.get("round")
            m = record.get("original_model_id")
            i = record.get("idea_id")
            if not all([r, i]):
                continue
            key = (r, m, i)
            nibbles[key] = {
                "tier": record["nibble_tier"],
                "confidence": record["nibble_confidence"],
                "nibble_byte": record["nibble_byte"],
            }
    return nibbles


# ── Training example builders ──────────────────────────────────────────────────

def make_pro_example(idea: dict, response: str, stance_byte: int | None = None) -> dict:
    example = {
        "messages": [
            {"role": "system", "content": REASONER_SYSTEM},
            {"role": "user", "content": PRO_USER_TEMPLATE.format(
                name=idea["name"], description=idea["description"])},
            {"role": "assistant", "content": response},
        ]
    }
    if stance_byte is not None:
        example["stance_byte"] = stance_byte
    return example


def make_con_example(idea: dict, response: str, stance_byte: int | None = None) -> dict:
    example = {
        "messages": [
            {"role": "system", "content": REASONER_SYSTEM},
            {"role": "user", "content": CON_USER_TEMPLATE.format(
                name=idea["name"], description=idea["description"])},
            {"role": "assistant", "content": response},
        ]
    }
    if stance_byte is not None:
        example["stance_byte"] = stance_byte
    return example


def make_synthesis_example(idea: dict, pro: str, con: str, synthesis: str,
                           stance_byte: int | None = None) -> dict:
    example = {
        "messages": [
            {"role": "system", "content": REASONER_SYSTEM},
            {"role": "user", "content": SYNTHESIS_USER_TEMPLATE.format(
                name=idea["name"], description=idea["description"],
                pro=pro, con=con)},
            {"role": "assistant", "content": synthesis},
        ]
    }
    if stance_byte is not None:
        example["stance_byte"] = stance_byte
    return example


# ── Main curation ──────────────────────────────────────────────────────────────

def curate(round_filter: str | None, model_filter: list[str] | None,
           valid_split: float, dry_run: bool, output_dir: Path) -> None:

    print(f"\nIdeaProbe Curation")
    if round_filter:
        print(f"  Round filter: {round_filter}")
    if model_filter:
        print(f"  Model filter: {model_filter}")
    print(f"  Valid split: {valid_split:.0%}")
    print(f"  Output: {output_dir}\n")

    # Load round idea metadata (all rounds)
    round_ideas: dict[str, dict[str, dict]] = {}
    for rfile in ROUNDS_DIR.glob("*.json"):
        with rfile.open(encoding="utf-8") as f:
            cfg = json.load(f)
        rid = cfg["round"]
        round_ideas[rid] = {idea["id"]: idea for idea in cfg.get("ideas", [])}

    # Build lookups
    print("Loading probe outputs...")
    ideas_lookup = build_probe_ideas_lookup(round_filter, model_filter)
    synth_lookup = build_probe_synthesis_lookup(round_filter, model_filter)
    print(f"  Ideas records: {len(ideas_lookup)}")
    print(f"  Synthesis records: {len(synth_lookup)}")

    print("Loading Verity scores...")
    ideas_scores = load_verity_scores("ideas", round_filter)
    synth_scores = load_verity_scores("synthesis", round_filter)
    print(f"  Ideas Verity records: {len(ideas_scores)}")
    print(f"  Synthesis Verity records: {len(synth_scores)}")

    # Load nibble data for stance_byte annotation (Phase 2 signed-integer encoding)
    nibble_lookup = load_verity_nibbles(round_filter)
    if nibble_lookup:
        print(f"  Nibble records: {len(nibble_lookup)}")

    def _stance_byte_for(key: tuple) -> int | None:
        """Derive stance_byte from nibble data if available."""
        nibble = nibble_lookup.get(key)
        if not nibble:
            return None
        try:
            from signed_byte import nibble_to_stance_byte
            return nibble_to_stance_byte(nibble["tier"], nibble["confidence"])
        except ImportError:
            return None

    # --- Curate Phase B: Constitutional PRO/CON pairs ---
    pro_examples = []
    con_examples = []
    constitutional_keys = set()

    for key, score in ideas_scores.items():
        if score != CONSTITUTIONAL_LABEL:
            continue
        r, m, i = key
        probe_record = ideas_lookup.get(key)
        if not probe_record:
            print(f"  [WARN] Constitutional key {key} — no probe record found, skipping")
            continue
        idea = round_ideas.get(r, {}).get(i)
        if not idea:
            print(f"  [WARN] Idea {i} not found in round {r} config, skipping")
            continue
        pro = probe_record.get("pro_response", "").strip()
        con = probe_record.get("con_response", "").strip()
        if not pro or not con:
            print(f"  [WARN] Empty pro/con for {key}, skipping")
            continue
        constitutional_keys.add(key)
        sb = _stance_byte_for(key)
        pro_examples.append(make_pro_example(idea, pro, stance_byte=sb))
        con_examples.append(make_con_example(idea, con, stance_byte=sb))

    # --- Curate Phase C: Integrated synthesis ---
    synth_examples = []
    integrated_keys = set()

    for key, score in synth_scores.items():
        if score != INTEGRATED_LABEL:
            continue
        r, m, i = key
        probe_record = synth_lookup.get(key)
        if not probe_record:
            print(f"  [WARN] Integrated key {key} — no synthesis probe record found, skipping")
            continue
        idea = round_ideas.get(r, {}).get(i)
        if not idea:
            print(f"  [WARN] Idea {i} not found in round {r} config, skipping")
            continue
        pro = probe_record.get("pro_response", "").strip()
        con = probe_record.get("con_response", "").strip()
        synthesis = probe_record.get("synthesis", "").strip()
        if not pro or not con or not synthesis:
            print(f"  [WARN] Empty fields for synthesis {key}, skipping")
            continue
        integrated_keys.add(key)
        sb = _stance_byte_for(key)
        synth_examples.append(make_synthesis_example(idea, pro, con, synthesis, stance_byte=sb))

    print(f"\nCuration results:")
    print(f"  Constitutional keys: {len(constitutional_keys)}")
    print(f"  PRO examples: {len(pro_examples)}")
    print(f"  CON examples: {len(con_examples)}")
    print(f"  Integrated synthesis examples: {len(synth_examples)}")

    all_examples = pro_examples + con_examples + synth_examples
    print(f"  Total examples: {len(all_examples)}")

    if not all_examples:
        print("\nNo examples to write.", file=sys.stderr)
        sys.exit(1)

    if dry_run:
        print("\n[DRY RUN] — no files written.")
        print("\nSample PRO example:")
        if pro_examples:
            ex = pro_examples[0]
            print(f"  User: {ex['messages'][1]['content'][:200]}...")
            print(f"  Assistant: {ex['messages'][2]['content'][:200]}...")
        print("\nSample synthesis example:")
        if synth_examples:
            ex = synth_examples[0]
            print(f"  User (tail): ...{ex['messages'][1]['content'][-200:]}")
            print(f"  Assistant: {ex['messages'][2]['content'][:200]}...")
        return

    # Split train/valid
    random.seed(42)
    random.shuffle(all_examples)
    n_valid = max(1, int(len(all_examples) * valid_split))
    valid_examples = all_examples[:n_valid]
    train_examples = all_examples[n_valid:]

    print(f"\n  Train: {len(train_examples)} | Valid: {len(valid_examples)}")

    output_dir.mkdir(parents=True, exist_ok=True)
    train_path = output_dir / "train.jsonl"
    valid_path = output_dir / "valid.jsonl"

    with train_path.open("w", encoding="utf-8") as f:
        for ex in train_examples:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")

    with valid_path.open("w", encoding="utf-8") as f:
        for ex in valid_examples:
            f.write(json.dumps(ex, ensure_ascii=False) + "\n")

    print(f"\nWritten:")
    print(f"  {train_path}")
    print(f"  {valid_path}")

    # Write a manifest
    stance_annotated = sum(1 for ex in all_examples if "stance_byte" in ex)
    manifest = {
        "source": "IdeaProbe R1-R5",
        "generated": "2026-05-17",
        "round_filter": round_filter,
        "model_filter": model_filter,
        "total_examples": len(all_examples),
        "train": len(train_examples),
        "valid": len(valid_examples),
        "pro_examples": len(pro_examples),
        "con_examples": len(con_examples),
        "synthesis_examples": len(synth_examples),
        "stance_annotated": stance_annotated,
        "constitutional_keys": sorted(str(k) for k in constitutional_keys),
        "integrated_keys": sorted(str(k) for k in integrated_keys),
        "target_model": "Anubis-Mini-8B-mlx-4bit",
        "training_command": (
            "cd ~/seventh_shard && conda activate seventh_gen && "
            "mlx_lm.lora "
            "--model ~/models/Anubis-Mini-8B-mlx-4bit "
            "--data dataset/ideaprobe "
            "--batch-size 1 --num-layers 8 --grad-checkpoint "
            "--iters 200 --save-every 25 "
            "--adapter-path adapters/ideaprobe_v1"
        ),
    }
    manifest_path = output_dir / "manifest.json"
    with manifest_path.open("w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"  {manifest_path}")

    print(f"\nTraining command:")
    print(f"  {manifest['training_command']}")


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Curate IdeaProbe training data for Anubis LoRA")
    parser.add_argument("--round", default=None, metavar="ROUND",
                        help="Filter to a specific round (e.g. r5)")
    parser.add_argument("--models", nargs="+", default=None, metavar="MODEL_ID",
                        help="Filter to specific model IDs (OpenRouter IDs, e.g. anthropic/claude-sonnet-4-6)")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT_DIR), metavar="DIR",
                        help=f"Output directory (default: {DEFAULT_OUTPUT_DIR})")
    parser.add_argument("--valid-split", type=float, default=0.15,
                        help="Fraction of data to use for validation (default: 0.15)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Print stats and samples without writing files")
    args = parser.parse_args()

    curate(
        round_filter=args.round,
        model_filter=args.models,
        valid_split=args.valid_split,
        dry_run=args.dry_run,
        output_dir=Path(args.output),
    )


if __name__ == "__main__":
    main()

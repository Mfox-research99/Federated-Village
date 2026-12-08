#!/usr/bin/env python3
"""
syntopicon_graph.py — Stage 2, step 1: parse the Syntopicon into a concept graph.

Each Great Idea file (~138 of them) contributes:
  - a NODE: name, working definition, sub-questions (the internal tension axes)
  - EDGES: its `## Cross-cuts` wikilinks to other Great Ideas, each carrying a
    GLOSS that names the shared aspect. That gloss IS the hidden hinge — it is
    why two ideas connect and what tension they share, written by a human.

This is the substrate for the surprise engine: the constrained 2nd-degree walk
(step 3) traverses these authored cross-cut edges only, so the connection is
always a real conceptual tension (anti-absurdism by construction). Embeddings
(step 2) supply only the distance metric that makes setup/punchline far apart.

Output: syntopicon_graph.json  { "nodes": {...}, "edges": [...] }

Usage:
  python syntopicon_graph.py            # parse, write json, print stats
  python syntopicon_graph.py --paths    # also show sample distant 2-hop paths
"""

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

DEFAULT_SYNTOPICON_DIR = Path(
    "~/vault/"
    "AI Research/Research/Great_Books/Syntopicon"
).expanduser()

WIKILINK = re.compile(r"\[\[([^\]|]+?)(?:\|[^\]]+)?\]\]")
SECTION = re.compile(r"^##\s+(.+?)\s*$", re.MULTILINE)


def section_body(text: str, name: str) -> str:
    """Return the text under a `## name` heading up to the next `## ` heading."""
    heads = list(SECTION.finditer(text))
    for i, m in enumerate(heads):
        if m.group(1).strip().lower() == name.lower():
            start = m.end()
            end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
            return text[start:end].strip()
    return ""


def parse_idea(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    name = path.stem

    definition = section_body(text, "Working definition")
    # collapse whitespace, trim
    definition = re.sub(r"\s+", " ", definition).strip()

    # sub-questions = `### Sub-question: ...` headers
    sq_body = section_body(text, "Sub-questions")
    subqs = [
        re.sub(r"^Sub-question:\s*", "", h.strip())
        for h in re.findall(r"^###\s+(.+?)\s*$", sq_body, re.MULTILINE)
    ]

    # cross-cuts = `- Target — gloss` lines under ## Cross-cuts
    xc_body = section_body(text, "Cross-cuts")
    crosscuts = []
    for line in xc_body.splitlines():
        line = line.strip()
        if not line.startswith("-"):
            continue
        m = WIKILINK.search(line)
        if not m:
            continue
        target = m.group(1).strip()
        # gloss: text after the first em/en dash following the link
        gloss = ""
        tail = line[m.end():]
        gm = re.search(r"[—–-]\s*(.+)$", tail)
        if gm:
            gloss = gm.group(1).strip()
        crosscuts.append({"target": target, "gloss": gloss})

    return {
        "name": name,
        "definition": definition,
        "sub_questions": subqs,
        "cross_cuts": crosscuts,
    }


def build_graph(syn_dir: Path):
    nodes = {}
    for p in sorted(syn_dir.glob("*.md")):
        idea = parse_idea(p)
        nodes[idea["name"]] = idea

    # edges: keep only those whose target is also a parsed idea node
    edges = []
    valid = set(nodes)
    for name, idea in nodes.items():
        for xc in idea["cross_cuts"]:
            if xc["target"] in valid:
                edges.append({"source": name, "target": xc["target"], "gloss": xc["gloss"]})
    return nodes, edges


def adjacency(edges):
    adj = defaultdict(set)
    for e in edges:
        adj[e["source"]].add(e["target"])
        adj[e["target"]].add(e["source"])  # treat cross-cuts as undirected tension links
    return adj


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(DEFAULT_SYNTOPICON_DIR))
    ap.add_argument("--out", default="syntopicon_graph.json")
    ap.add_argument("--paths", action="store_true", help="show sample 2-hop paths")
    args = ap.parse_args()

    syn_dir = Path(args.dir)
    nodes, edges = build_graph(syn_dir)
    Path(args.out).write_text(json.dumps({"nodes": nodes, "edges": edges}, indent=2, ensure_ascii=False))

    adj = adjacency(edges)
    degrees = sorted(((len(v), k) for k, v in adj.items()), reverse=True)
    n_no_def = sum(1 for n in nodes.values() if not n["definition"])
    n_no_xc = sum(1 for n in nodes.values() if not n["cross_cuts"])

    print(f"nodes: {len(nodes)} | edges (resolved): {len(edges)} | "
          f"avg degree: {2*len(edges)/max(len(nodes),1):.1f}")
    print(f"nodes missing definition: {n_no_def} | missing cross-cuts: {n_no_xc}")
    print(f"top-degree ideas: " + ", ".join(f"{k}({d})" for d, k in degrees[:8]))
    print(f"wrote {args.out}")

    if args.paths:
        # show a few 2-hop paths where endpoints do NOT share a direct edge
        # (candidate "far but connected" hinges for the surprise engine)
        import itertools, random
        random.seed(7)
        names = list(nodes)
        shown = 0
        print("\nsample 2-hop paths (setup → hinge → punchline), no direct edge:")
        for _ in range(4000):
            a = random.choice(names)
            mids = list(adj[a])
            if not mids:
                continue
            mid = random.choice(mids)
            ends = [x for x in adj[mid] if x != a and x not in adj[a]]
            if not ends:
                continue
            b = random.choice(ends)
            # gloss on the a–mid edge names the shared aspect (the hinge)
            gloss = next((e["gloss"] for e in edges
                          if {e["source"], e["target"]} == {a, mid}), "")
            print(f"  {a} → [{mid}] → {b}")
            if gloss:
                print(f"      hinge via {mid}: {gloss[:100]}")
            shown += 1
            if shown >= 6:
                break


if __name__ == "__main__":
    main()

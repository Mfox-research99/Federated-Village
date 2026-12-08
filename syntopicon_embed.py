#!/usr/bin/env python3
"""
syntopicon_embed.py — Stage 2, step 2+3: vectors + the constrained walk.

Step 2 (vectors): embed each Great Idea node (name + definition + sub-questions)
with OpenAI text-embedding-3-small. Saved to syntopicon_vectors.npz.

Step 3 (selection): the constrained 2nd-degree walk. Among graph-connected
2-hop paths (setup → hinge → punchline) — where the connection is an AUTHORED
cross-cut, so it is a real conceptual tension — rank by embedding DISTANCE
between setup and punchline. Far + connected = "surprising yet inevitable."
The graph guarantees inevitability; the vectors supply surprise.

Requires OPENAI_API_KEY (env or federated_village/.env). Distinct from
OPENROUTER_API_KEY. ~138 short embeddings, one-time, ~1 cent.

Usage:
  python syntopicon_embed.py --embed                  # build vectors (one-time)
  python syntopicon_embed.py --walk --seed Death      # show surprising hinges from a seed
  python syntopicon_embed.py --walk --seed Justice --topk 8
"""

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

GRAPH_FILE = Path("syntopicon_graph.json")
VECTORS_FILE = Path("syntopicon_vectors.npz")
# Match the Great Books / Dollard-Heaviside corpus embedder for one shared vector
# space: openai/text-embedding-3-small routed THROUGH OpenRouter (not the OpenAI
# API direct). See Topics/corpus-embeddings-architecture.md.
EMBED_MODEL = "openai/text-embedding-3-small"
OPENROUTER_BASE = "https://openrouter.ai/api/v1"


def get_embed_key() -> str:
    key = os.environ.get("OPENROUTER_API_KEY", "")
    if not key:
        env = Path(".env")
        if env.exists():
            for line in env.read_text().splitlines():
                if line.startswith("OPENROUTER_API_KEY="):
                    key = line.split("=", 1)[1].strip().strip('"').strip("'")
                    break
    if not key:
        sys.exit("OPENROUTER_API_KEY not set. Add it to federated_village/.env or export it.")
    return key


# backward-compatible alias
get_openai_key = get_embed_key


def embed_texts(texts, key=None):
    """Embed a list of texts with text-embedding-3-small; return unit-normalized array."""
    from openai import OpenAI

    client = OpenAI(base_url=OPENROUTER_BASE, api_key=key or get_embed_key())
    vecs = []
    B = 128
    for i in range(0, len(texts), B):
        resp = client.embeddings.create(model=EMBED_MODEL, input=texts[i : i + B])
        vecs.extend(d.embedding for d in resp.data)
    M = np.array(vecs, dtype=np.float32)
    M /= (np.linalg.norm(M, axis=1, keepdims=True) + 1e-9)
    return M


def node_text(node: dict) -> str:
    parts = [node["name"], node.get("definition", "")]
    parts += node.get("sub_questions", [])
    return ". ".join(p for p in parts if p)[:6000]


def do_embed():
    from openai import OpenAI

    graph = json.loads(GRAPH_FILE.read_text())
    nodes = graph["nodes"]
    names = list(nodes)
    texts = [node_text(nodes[n]) for n in names]

    client = OpenAI(base_url=OPENROUTER_BASE, api_key=get_embed_key())
    # text-embedding-3-small accepts a batch list
    vecs = []
    B = 128
    for i in range(0, len(texts), B):
        resp = client.embeddings.create(model=EMBED_MODEL, input=texts[i : i + B])
        vecs.extend(d.embedding for d in resp.data)
    M = np.array(vecs, dtype=np.float32)
    M /= (np.linalg.norm(M, axis=1, keepdims=True) + 1e-9)  # unit-normalize → cosine via dot
    np.savez(VECTORS_FILE, names=np.array(names), vectors=M)
    print(f"embedded {len(names)} nodes → {VECTORS_FILE} (dim {M.shape[1]})")


def load_vectors():
    if not VECTORS_FILE.exists():
        sys.exit(f"{VECTORS_FILE} missing — run with --embed first.")
    d = np.load(VECTORS_FILE, allow_pickle=True)
    names = list(d["names"])
    M = d["vectors"]
    idx = {n: i for i, n in enumerate(names)}
    return names, M, idx


def build_adj(edges):
    from collections import defaultdict

    adj = defaultdict(set)
    gloss = {}
    for e in edges:
        adj[e["source"]].add(e["target"])
        adj[e["target"]].add(e["source"])
        gloss[frozenset((e["source"], e["target"]))] = e["gloss"]
    return adj, gloss


def walk(seed, topk):
    graph = json.loads(GRAPH_FILE.read_text())
    adj, gloss = build_adj(graph["edges"])
    names, M, idx = load_vectors()
    if seed not in idx:
        sys.exit(f"seed '{seed}' not a known idea. e.g. {names[:10]}")

    # candidate punchlines: 2 hops away, NOT directly connected to seed
    direct = adj[seed]
    cands = []  # (distance, mid, punchline)
    for mid in direct:
        for end in adj[mid]:
            if end == seed or end in direct:
                continue
            sim = float(M[idx[seed]] @ M[idx[end]])  # cosine (unit vecs)
            cands.append((1.0 - sim, mid, end))
    if not cands:
        sys.exit(f"no 2-hop non-adjacent paths from {seed}")
    cands.sort(reverse=True)  # most distant (most surprising) first
    seen = set()
    print(f"surprising hinges from [{seed}] — far punchline, connected via a real cross-cut:\n")
    shown = 0
    for dist, mid, end in cands:
        if end in seen:
            continue
        seen.add(end)
        g = gloss.get(frozenset((seed, mid)), "")
        print(f"  {seed} → [{mid}] → {end}   (distance {dist:.3f})")
        if g:
            print(f"      hinge: {g[:110]}")
        shown += 1
        if shown >= topk:
            break


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--embed", action="store_true", help="build vectors (one-time)")
    ap.add_argument("--walk", action="store_true", help="show surprising hinges from --seed")
    ap.add_argument("--seed", default="Death")
    ap.add_argument("--topk", type=int, default=8)
    args = ap.parse_args()

    if args.embed:
        do_embed()
    if args.walk:
        walk(args.seed, args.topk)
    if not (args.embed or args.walk):
        ap.print_help()


if __name__ == "__main__":
    main()

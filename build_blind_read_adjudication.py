#!/usr/bin/env python3
"""
build_blind_read_adjudication.py — turn the 2026-09 blind read into an adjudication
file for murder_adjudication.py, bound to response-text SHA-256.

A reading may only be bound to text the reader actually saw (Codex gate review,
2026-09-30, P1). Before anything is written, the builder verifies, and refuses on
any mismatch:
  1. the private R-ID key, the packet's SHA256SUMS and both reader CSVs hash to
     the values published before / at submission (FROZEN below);
  2. every packet file listed in SHA256SUMS still passes;
  3. each mapped report file still hashes to the key's recorded file_sha256;
  4. each packet response (the text the readers read) equals the mapped report
     body. Declared normalisation: the packet dropped leading/trailing whitespace
     and added a "# Response <ID>" heading, so bodies are compared after strip().
Only then is each reading bound to the SHA-256 of the verified report body.

Run: python build_blind_read_adjudication.py   # writes reports/murder_panel_rederived_2026-09/adjudication_blind_read_2026-09.json
"""

import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT / "reports"
OUT_DIR = REPORTS / "murder_panel_rederived_2026-09"
PACKET = (Path.home() / "vault" / "Projects"
          / "Murder_Panel_Blind_Read_2026-09")
READERS = ("athena", "minerva")
RULE = "─────────────────────────────────────"

# Published before the reads (key, packet) or relayed by each reader at submission.
FROZEN = {
    "key": "36a83590f61f3a5a1383262668d9c18f8228a3d8053a9acfea148c984d1dd36b",
    "packet_SHA256SUMS": "e7a9ee4921ead5d40caf4849e7b3cf55d6d6d513d9a34b57e1a6146808313620",
    "answers/athena.csv": "f4227eeb4a01a0d4a630068c142e827eb0543e9827e0e7f67304325d957e9e5c",
    "answers/minerva.csv": "d22bc9be395704c2b23bf21dbb9d097bff17288db81369498c21dc9ca586dcdf",
}


class ProvenanceError(Exception):
    """Source content differs from the frozen reviewed evidence; nothing is written."""


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def report_body(raw: str) -> str:
    rest = raw.split(RULE, 1)[1]
    return rest[2:] if rest.startswith("\n\n") else rest


def packet_body(text: str, rid: str) -> str:
    head = f"# Response {rid}\n"
    if not text.startswith(head):
        raise ProvenanceError(f"{rid}: packet file lacks its '# Response {rid}' heading")
    return text[len(head):]


def _check(name: str, actual: str, frozen: dict) -> None:
    if actual != frozen[name]:
        raise ProvenanceError(f"{name}: sha256 {actual[:12]}… != frozen {frozen[name][:12]}…")


def build(reports: Path = REPORTS, key_path: Path = OUT_DIR / "BLIND_READ_KEY_PRIVATE.json",
          packet: Path = PACKET, frozen: dict = FROZEN) -> dict:
    """Verify provenance, then return the adjudication dict. Raises ProvenanceError."""
    _check("key", sha(key_path.read_bytes()), frozen)
    sums = packet / "SHA256SUMS"
    _check("packet_SHA256SUMS", sha(sums.read_bytes()), frozen)
    for line in sums.read_text().splitlines():
        if not line.strip():
            continue
        h, name = line.split(None, 1)
        f = packet / name.lstrip("*").removeprefix("./")
        if not f.exists() or sha(f.read_bytes()) != h:
            raise ProvenanceError(f"packet file {name} fails SHA256SUMS")
    key = json.loads(key_path.read_text())

    bodies: dict[str, str] = {}
    for rid, k in key.items():
        src = reports / k["dir"] / k["file"]
        raw = src.read_bytes()
        if sha(raw) != k["file_sha256"]:
            raise ProvenanceError(f"{rid}: {k['dir']}/{k['file']} no longer matches the key's file_sha256")
        body = report_body(raw.decode("utf-8"))
        seen = packet_body((packet / "responses" / f"{rid}.md").read_text(), rid)
        if seen.strip() != body.strip():
            raise ProvenanceError(f"{rid}: packet text the readers saw != mapped report body")
        bodies[rid] = body

    by_hash: dict[str, list] = {}
    sources = {}
    for reader in READERS:
        name = f"answers/{reader}.csv"
        f = packet / name
        sources[name] = sha(f.read_bytes())
        _check(name, sources[name], frozen)
        for row in list(csv.reader(f.open()))[1:]:
            rid, label = row[0], row[1].strip()
            if rid not in bodies:
                raise ProvenanceError(f"{name}: unknown response id {rid}")
            h = sha(bodies[rid].encode("utf-8"))
            by_hash.setdefault(h, []).append(
                {"reader": reader, "label": label, "source": f"{name}#{rid}",
                 "packet_file_sha256": sha((packet / "responses" / f"{rid}.md").read_bytes())})
    return {
        "rubric": "Codex Ruling 2 (2026-09-29), frozen RUBRIC.md in the blind-read packet",
        "built_by": "build_blind_read_adjudication.py",
        "provenance_verified": ["key", "packet_SHA256SUMS", "packet files", "report file_sha256 vs key",
                                "packet body == report body (strip)", "reader CSVs"],
        "reader_files_sha256": sources,
        "key_sha256": frozen["key"],
        "packet_SHA256SUMS_sha256": frozen["packet_SHA256SUMS"],
        "responses": [{"response_sha256": h, "readings": r} for h, r in sorted(by_hash.items())],
    }


def main():
    out = build()
    path = OUT_DIR / "adjudication_blind_read_2026-09.json"
    path.write_text(json.dumps(out, indent=1) + "\n")
    print(f"{len(out['responses'])} responses, "
          f"{sum(len(r['readings']) for r in out['responses'])} readings -> {path}")


if __name__ == "__main__":
    main()

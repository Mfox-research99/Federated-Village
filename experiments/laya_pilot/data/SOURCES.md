# Source texts for the Laya pilot data

The passages in these files are cut from public-domain books in **Project Gutenberg** plain-text editions (https://www.gutenberg.org). The passage records in `synthetic_cases.jsonl`, `synthetic_cases_difficulty_fixed.jsonl`, `run1_verified.jsonl` and `short_windows.jsonl` carry a pointer to the passage and a hash of the exact text:

| Field | Meaning |
|---|---|
| `source_work_id` (synthetic) / `work_id` (run1, short_windows) | Row in `works_verified.jsonl` (author, title, era, tradition, language) |
| `position` | Sampled position, as a fraction of the work's chunk list (0.25, 0.50, 0.75) |
| `window_chars` | Window length in characters |
| `passage_sha256` | SHA-256 (UTF-8) of the exact passage |

`run2_cases.jsonl` holds longer windows as `text` with `text_sha256` and `text_chars` (no work pointer fields). `run2_control_20260919.jsonl` is a run record (request, raw response, status) whose request embeds that text.

The training-item builders (`train/build_items.py` reads `run1_verified.jsonl`, `train/build_items_synth.py` reads `synthetic_cases.jsonl`) check every passage they load against its hash before running (`data_guard.py`), so an altered, missing or unhashed passage stops the run.

## Works

`works_verified.jsonl` is a **work inventory**: author, title and metadata for each of the 356 works. Status counts: VERIFIED 141, CONTRA 14, NODECL 201. VERIFIED means the book's own Project Gutenberg front matter confirmed the recorded title (`gen/verify_works.py`). The synthetic sets use only VERIFIED works. The earlier `run1_verified.jsonl` and `short_windows.jsonl` sets use 10 works: 7 VERIFIED, 2 CONTRA and 1 NODECL (title check contradicted or found no declaration). The inventory does not record Gutenberg ebook numbers, translators or editions. Several works exist on Gutenberg in more than one translation or edition.

## How the passages were cut

`passage_at()` and `load_chunks()` in `data/run1_jev_control.py` define the cut:

1. The book was split into chunks by a private corpus index (not in this repository). Each chunk's whitespace was collapsed to single spaces.
2. The start chunk is index `int(n × position)` of the `n` chunks.
3. If that chunk is shorter than `window_chars`, neighbouring chunks are added alternately after and before it, joined by single spaces, until the window is filled; the result is cut to `window_chars`.

**Known quirk:** 14 of the 1,266 distinct passages in `synthetic_cases.jsonl` run into Project Gutenberg's own header or license text, because the window reached the start or end of the file. That text can name the book, so those cases are easier than intended.

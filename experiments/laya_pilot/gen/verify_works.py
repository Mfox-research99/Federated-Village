import os
"""Stage 1: decide which works may be used as a source of TRUE labels.

A synthetic MATCHES label is only as good as the corpus metadata, and 24 works
were recently found holding a different book. So we do not trust the works table:
we read each work's own front matter and require it to CONFIRM the recorded title.

Policy is deliberately conservative -- losing a usable work is cheap, admitting a
contaminated one silently poisons every label generated from it:
  VERIFIED   declaration present and overlaps the recorded title  -> usable
  CONTRA     declaration present and contradicts it               -> excluded (suspect)
  NODECL     no self-declaration (archive.org / sacred-texts)     -> excluded from training pool
"""
import sqlite3, json, re, sys, unicodedata

DB = os.path.expanduser("~/hermes/.index/corpus.db")
DECL = re.compile(r"project gutenberg(?:'s)?\s+(?:e-?book|e-?text)?\s*(?:of\s+)?(.{3,180}?)\s*(?:this e-?book|this e-?text|,\s*by\s|\sby\s|\n|$)", re.I|re.S)
STOP = {"the","of","a","an","and","or","on","in","to","complete","volume","vol","book",
        "books","part","selected","works","with","from","his","her","its","by","new",
        "first","second","third","edition","translated","translation"}

def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9 ]+", " ", s)

def toks(s):
    return {w for w in norm(s).split() if w and w not in STOP and len(w) > 2}

con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
works = con.execute("select id,library,tradition,author,work_title,era,language,chunk_count from works").fetchall()
out, counts = [], {"VERIFIED":0,"CONTRA":0,"NODECL":0,"NOTEXT":0}
for (wid, lib, trad, author, title, era, lang, cc) in works:
    rows = con.execute("select c8 from chunks_fts_content where c1=? order by cast(c7 as integer) limit 3",(wid,)).fetchall()
    head = " ".join(" ".join((r[0] or "").split()) for r in rows)[:6000]
    if not head:
        st, decl = "NOTEXT", None
    else:
        m = DECL.search(head)
        if not m:
            st, decl = "NODECL", None
        else:
            decl = " ".join(m.group(1).split())
            dt, ct = toks(decl), toks(title)
            at = toks(author)
            # author tokens must not carry the match on their own
            inter = (dt & ct) - at
            st = "VERIFIED" if inter else "CONTRA"
    counts[st] += 1
    out.append({"work_id":wid,"library":lib,"tradition":trad,"author":author,"title":title,
                "era":era,"language":lang,"chunk_count":cc,"status":st,"declared":decl})

with open("/tmp/works_verified.jsonl","w") as f:
    for o in out: f.write(json.dumps(o)+"\n")
print(json.dumps(counts, indent=1), file=sys.stderr)
print(f"total {len(out)}", file=sys.stderr)

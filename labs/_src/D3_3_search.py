# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx>=0.28", "pydantic>=2.11", "numpy>=2.0", "pandas>=2.2"]
# ///
# %% [markdown]
# # Lab 3.3 · Keyword and embedding search
#
# Day 3 · Session 3 (Search: keywords, embeddings and Arabic text) · 35 min.
#
# A grounded answer is only as good as the sections it was given. You build two searches over the handbook, one
# by keywords in SQLite and one by embeddings, fold Arabic spellings first, measure both on the 22 answerable
# questions, and fuse their rankings.
#
# **Reference state.** `data/handbook/` and `data/questions.jsonl` (the `sections` field says which sections hold
# each answer). Nothing from Lab 3.2.
#
# **Tasks**
# - [ ] 1 · Arabic normalisation (6')
# - [ ] 2 · SQLite full-text search over the sections (8')
# - [ ] 3 · Embedding search (8')
# - [ ] 4 · Hit at 1 and recall at 3 (8')
# - [ ] 5 · Fuse the two rankings (5')
# - [ ] ✱ Stretch · Find the question both searches miss and say why

# %%
import os, sys, subprocess
from pathlib import Path

IN_COLAB = "google.colab" in sys.modules
if IN_COLAB:
    REPO_URL = "https://github.com/SDAIAAcademy/dev-llm-201.git"
    if not Path("/content/dev-llm-201").exists():
        subprocess.run(["git", "clone", "-q", REPO_URL, "/content/dev-llm-201"], check=True)
    os.chdir("/content/dev-llm-201/labs")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", "requirements-colab.txt"], check=True)
    try:
        from google.colab import userdata
        os.environ["OPENROUTER_API_KEY"] = userdata.get("OPENROUTER_API_KEY")
    except Exception:
        print("No key in Colab Secrets: the labs run on the scripted stand-in.")
else:
    while not Path("desk.py").exists() and Path.cwd() != Path.cwd().parent:
        os.chdir("..")  # solutions/ notebooks run from labs/
sys.path.insert(0, os.getcwd())

import json
import re
import sqlite3
import numpy as np
import pandas as pd
import desk as D
import gateway as G
print("mode:", G.mode(), "| quick:", D.QUICK)

BOOK = D.handbook()
QUESTIONS = [q for q in D.load_jsonl("questions.jsonl") if q["answerable"]]
# one passage per language half of each section
PASSAGES = [(sid, lang, text) for sid, body in BOOK.items() for lang, text in zip(("en", "ar"), D.halves(body))]
print(len(PASSAGES), "passages;", PASSAGES[1][2][:80])

# %% [markdown]
# ## 1 · Arabic normalisation (6')
#
# The same Arabic word can be typed several ways: with or without hamza on the alif, taa marbuta or haa, alif
# maqsura or yaa, with diacritics or none, with Arabic-Indic digits or Western ones. A search that does not fold
# them misses matches.
#
# ✏️ **Exercise** · Write `fold(text)`: Arabic-Indic digits to Western, remove diacritics (U+064B to U+0652) and
# tatweel (U+0640), map أ إ آ to ا, ة to ه, ى to ي, and lower-case the rest.

# %%
def fold(text: str) -> str:
    # BEGIN SOLUTION
    text = text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    text = re.sub(r"[ً-ْـ]", "", text)
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ة", "ه"), ("ى", "ي")):
        text = text.replace(a, b)
    return text.lower()
    # END SOLUTION


PAIRS = [("الإلغاء", "الالغاء"), ("رسوم الخيمة", "رسوم الخيمه"), ("يُبَتّ", "يبت"), ("المستشفى", "المستشفي"),
         ("QP-٢٠٢٧-٠٠٤٢", "qp-2027-0042")]
try:
    for a, b in PAIRS:
        print(f"{a} → {fold(a)} | {b} → {fold(b)}")
    D.check(all(fold(a) == fold(b) for a, b in PAIRS), "each pair folds to the same text")
except NotImplementedError:
    fold = D.normalise_arabic
    print("✏️ fold() is not written yet: the course's D.normalise_arabic stands in")

# %% [markdown]
# ## 2 · SQLite full-text search over the sections (8')
#
# SQLite's FTS5 indexes text and ranks matches with BM25. Its `unicode61` tokenizer can remove diacritics too; the
# other folds are yours.
#
# ✏️ **Exercise** · Write `keyword_search(question, k)`: create an FTS5 table with the folded passages, search it with
# the question's words joined by `OR` (each in double quotes), order by `bm25`, and return the section ids of the
# best `k` distinct sections.

# %%
con = sqlite3.connect(":memory:")


def build_index():
    # BEGIN SOLUTION
    con.execute("CREATE VIRTUAL TABLE passages USING fts5(sid UNINDEXED, lang UNINDEXED, body, "
                "tokenize = 'unicode61 remove_diacritics 2')")
    con.executemany("INSERT INTO passages VALUES (?, ?, ?)", [(s, l, fold(t)) for s, l, t in PASSAGES])
    # END SOLUTION


def keyword_search(question: str, k: int = 3) -> list[str]:
    # BEGIN SOLUTION
    words = [w for w in re.findall(r"\w{3,}", fold(question)) if w not in D.STOP]
    if not words:
        return []
    query = " OR ".join(f'"{w}"' for w in words)
    rows = con.execute("SELECT sid FROM passages WHERE passages MATCH ? ORDER BY bm25(passages)", (query,)).fetchall()
    out = []
    for (sid,) in rows:
        if sid not in out:
            out.append(sid)
    return out[:k]
    # END SOLUTION


try:
    build_index()
    print(QUESTIONS[2]["question"], "→", keyword_search(QUESTIONS[2]["question"]))
except NotImplementedError:
    keyword_search = None
    print("✏️ the keyword search is not written yet")

# %% [markdown]
# ## 3 · Embedding search (8')
#
# An embedding model turns a text into a vector; texts with similar meaning get nearby vectors. `G.embed` sends a
# batch to the embedding route in `gateway.toml`. Without a key the stand-in returns vectors of hashed character
# groups: they find shared spellings, not shared meaning.
#
# ✏️ **Exercise** · Write `embedding_search(question, k)`: embed every passage once, embed the question, rank passages
# by cosine similarity, and return the best `k` distinct section ids.

# %%
def embed_passages() -> np.ndarray:
    # BEGIN SOLUTION
    vectors = np.array(G.embed([fold(t) for _, _, t in PASSAGES]), dtype=float)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    # END SOLUTION


def embedding_search(question: str, k: int = 3) -> list[str]:
    # BEGIN SOLUTION
    q = np.array(G.embed([fold(question)])[0], dtype=float)
    sims = P_VECS @ (q / np.linalg.norm(q))
    out = []
    for i in np.argsort(-sims):
        if PASSAGES[i][0] not in out:
            out.append(PASSAGES[i][0])
    return out[:k]
    # END SOLUTION


try:
    P_VECS = embed_passages()
    print(P_VECS.shape, "|", QUESTIONS[2]["question"], "→", embedding_search(QUESTIONS[2]["question"]))
except NotImplementedError:
    embedding_search = None
    print("✏️ the embedding search is not written yet")

# %% [markdown]
# ## 4 · Hit at 1 and recall at 3 (8')
#
# **Hit at 1**: the first result is a section that holds the answer. **Recall at 3**: the share of the answer's
# sections found in the first three. Both over the 22 answerable questions.
#
# ✏️ **Exercise** · Write `measure(search)` returning both, and the list of questions whose first result missed.

# %%
def measure(search) -> dict:
    # BEGIN SOLUTION
    hits, recalls, missed = [], [], []
    for q in QUESTIONS:
        found = search(q["question"], 3)
        gold = set(q["sections"])
        hits.append(bool(found) and found[0] in gold)
        recalls.append(len(gold & set(found)) / len(gold))
        if not hits[-1]:
            missed.append(q["id"])
    return {"hit@1": round(float(np.mean(hits)), 2), "recall@3": round(float(np.mean(recalls)), 2), "missed": missed}
    # END SOLUTION


SEARCHES = {"reference (desk.keyword_top)": lambda q, k: D.keyword_top(q, k, BOOK)}
if keyword_search:
    SEARCHES["keywords (FTS5)"] = keyword_search
if embedding_search:
    SEARCHES["embeddings"] = embedding_search
try:
    RESULTS = {name: measure(s) for name, s in SEARCHES.items()}
    print(pd.DataFrame(RESULTS).T[["hit@1", "recall@3"]].to_string(), "| embeddings:", G.mode())
except NotImplementedError:
    RESULTS = None
    print("✏️ measure() is not written yet")

# %% [markdown]
# ## 5 · Fuse the two rankings (5')
#
# Reciprocal rank fusion adds `1 / (60 + rank)` for every list a section appears in. A section ranked well by both
# searches rises; one found by only one search still counts.
#
# ✏️ **Exercise** · Write `fused(question, k)` from your two searches (top 10 of each).

# %%
def fused(question: str, k: int = 3) -> list[str]:
    # BEGIN SOLUTION
    score: dict[str, float] = {}
    for search in (keyword_search, embedding_search):
        for rank, sid in enumerate(search(question, 10), 1):
            score[sid] = score.get(sid, 0) + 1 / (60 + rank)
    return sorted(score, key=lambda s: -score[s])[:k]
    # END SOLUTION


if RESULTS and keyword_search and embedding_search:
    try:
        RESULTS["fused"] = measure(fused)
        print(pd.DataFrame(RESULTS).T[["hit@1", "recall@3"]].to_string())
    except NotImplementedError:
        print("✏️ fused() is not written yet")
if RESULTS:
    (D.workdir("D3_3") / "search.json").write_text(json.dumps(RESULTS | {"provider": G.mode()}, indent=1), encoding="utf-8")
    best = max(RESULTS.values(), key=lambda r: r["recall@3"])
    D.observe(best["recall@3"] >= RESULTS["reference (desk.keyword_top)"]["recall@3"], "your best search is no worse than the reference")

# %% [markdown]
# 🔍 Compare the missed lists. Which questions does each search miss, and are they in English or Arabic? Fee
# questions are worth a look: two sections talk about fees.

# %% [markdown]
# ## ✱ Stretch · The question both searches miss
#
# Find the questions whose first result is wrong for both searches, print the question and the section it should
# have found, and write one sentence on why.

# %%
def both_miss() -> list[str]:
    # BEGIN SOLUTION
    if not RESULTS or "embeddings" not in RESULTS:
        return []
    return sorted(set(RESULTS["keywords (FTS5)"]["missed"]) & set(RESULTS["embeddings"]["missed"]))
    # END SOLUTION


try:
    for qid in both_miss():
        q = next(x for x in QUESTIONS if x["id"] == qid)
        print(qid, q["question"], "→ should find", q["sections"], "| keywords:", keyword_search(q["question"], 3))
except NotImplementedError:
    pass

# %% [markdown]
# ## Checkpoint
#
# 1. Why fold Arabic before indexing and before searching, not only one of them?
#    <details><summary>Answer</summary>A match needs both sides spelled the same way; folding one side leaves the other's variants.</details>
# 2. The stand-in's embeddings are hashed character groups. What can they not do that a real embedding model can?
#    <details><summary>Answer</summary>Match texts with the same meaning in different words, or across languages.</details>
# 3. Why measure the search on its own, before measuring the answers?
#    <details><summary>Answer</summary>An answer cannot be right when the section that holds it was not retrieved; the search sets the ceiling.</details>
#
# **Carry forward.** `artifacts/D3_3/search.json` holds hit at 1 and recall at 3 for each search.

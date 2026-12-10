# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx>=0.28", "pydantic>=2.11", "numpy>=2.0", "pandas>=2.2"]
# ///
# %% [markdown]
# # Lab 3.1 · A fixed workflow before an agent
#
# Day 3 · Session 1 (Workflows, routing and when an agent loop earns its cost) · 35 min.
#
# Most of what applicants ask follows a known path: look up a case, book an inspection, answer from the handbook.
# You write those paths as plain code with one model call to route, run the same 20 requests through a tool loop
# that decides for itself, and compare correctness, model calls, tokens and run-to-run variance.
#
# **Reference state.** `data/requests.jsonl` (the first 20 requests), a fresh copy of `data/cases.sqlite`, and the
# course's reference tools in `permits.py`. Nothing from Day 2.
#
# **Tasks**
# - [ ] 1 · Draw the desk's three paths (5')
# - [ ] 2 · Route, extract, look up, reply: as code (10')
# - [ ] 3 · The same 20 requests through a tool loop (8')
# - [ ] 4 · Compare correctness, calls, tokens and variance (8')
# - [ ] 5 · Decide which path earns a loop (4')
# - [ ] ✱ Stretch · Add a fourth path for complaints without touching the other three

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

import re
import pandas as pd
import desk as D
import gateway as G
import permits as P
print("mode:", G.mode(), "| quick:", D.QUICK)

REQUESTS = D.load_jsonl("requests.jsonl")[: D.pick(20, 10)]
db = P.CaseDB(D.fresh_db("D3_1"))
BOOK = D.handbook()

# %% [markdown]
# ## 1 · Draw the desk's three paths (5')
#
# On paper first: for each kind of request, the steps in order. Then write them as data.
#
# ✏️ **Exercise** · Fill in `PATHS`: for each intent, the path it takes. `lookup` (status and documents: read the
# case), `booking` (find slots, then the applicant confirms), `handbook` (a fee question: answer from the handbook),
# and `officer` for everything Rafeef must not handle (cancellations, complaints).

# %%
def make_paths():
    # BEGIN SOLUTION
    return {"status": "lookup", "documents": "lookup", "book_inspection": "booking", "fee": "handbook",
            "cancel": "officer", "complaint": "officer"}
    # END SOLUTION


try:
    PATHS = make_paths()
except NotImplementedError:
    PATHS = D.reference("workflow_paths")
print(PATHS)
D.check(set(PATHS.values()) == {"lookup", "booking", "handbook", "officer"}, "every intent has one path")
EXPECTED = [PATHS[r["gold"]["intent"]] for r in REQUESTS]

# %% [markdown]
# ## 2 · Route, extract, look up, reply: as code (10')
#
# One model call decides the intent. Everything after it is code: the case number comes from a regular expression,
# the facts from the database, the wording from a template. Only the handbook path calls a model again.
#
# ✏️ **Exercise** · Write `workflow(text)`. Return `{"path", "reply", "calls", "tokens"}`.

# %%
ROUTER = ("You classify messages to Al-Qatad's permits help desk. Reply with exactly one label: status, documents, "
          "fee, book_inspection, cancel or complaint.")
ANSWER = ("You are Rafeef. Answer only from the sources and cite the section id in brackets. Reply in the same "
          "language as the question.")
CASE_RX = re.compile(r"QP-2027-\d{4}")
FEES = {"FT": "1,800", "FL": "350", "TN": "25", "EV": "900"}  # PH-16, for scoring only


def case_number(text: str) -> str | None:
    m = CASE_RX.search(D.normalise_arabic(text).upper())
    return m.group(0) if m else None


def workflow(text: str) -> dict:
    # BEGIN SOLUTION
    ar = bool(re.search(r"[؀-ۿ]", text))
    r = G.chat([{"role": "system", "content": ROUTER}, {"role": "user", "content": text}], temperature=0)
    calls, tokens = 1, r.input_tokens + r.output_tokens
    path = PATHS.get(r.text.strip().lower(), "officer")
    case = case_number(text)
    if path in ("lookup", "booking") and not case:
        return {"path": path, "reply": "ما رقم القضية؟" if ar else "Please send your case number (QP-2027-NNNN).",
                "calls": calls, "tokens": tokens}
    if path == "lookup":
        out = P.call_tool(db.impls(), "get_case", {"case_id": case})
        if "error" in out:
            reply = out["error"]
        else:
            reply = (f"حالة القضية {case}: {out['status']}." if ar else f"Case {case} is {out['status']}.")
            if out["missing_docs"]:
                reply += f" Missing: {out['missing_docs']}."
    elif path == "booking":
        out = P.call_tool(db.impls(), "find_slots", {"case_id": case})
        reply = out["error"] if "error" in out else "Free slots: " + ", ".join(
            f"{s['slot_id']} {s['day']}" for s in out["slots"][:3]) + ". Choose one, then press Confirm."
    elif path == "handbook":
        ids = D.keyword_top(text, 2, BOOK)
        a = G.chat([{"role": "system", "content": ANSWER},
                    {"role": "user", "content": D.sources_block(ids, BOOK) + f"\nQuestion: {text}"}], temperature=0)
        reply, calls, tokens = a.text, calls + 1, tokens + a.input_tokens + a.output_tokens
    else:
        reply = "سيتابع موظف طلبك." if ar else "An officer will handle this and reply to you."
    return {"path": path, "reply": reply, "calls": calls, "tokens": tokens}
    # END SOLUTION


try:
    print(workflow(REQUESTS[7]["text"]))
    WF = [workflow(r["text"]) for r in REQUESTS]
except NotImplementedError:
    WF = None
    print("✏️ workflow() is not written yet: step 4 compares the reference results")

# %% [markdown]
# ## 3 · The same 20 requests through a tool loop (8')
#
# The loop gets the three tools and decides on its own which to call and when to stop (`permits.run_loop`).
#
# ✏️ **Exercise** · Write `loop(text)` with the same return shape. Its path is read from the tools it called:
# `booking` if it called `find_slots` or `book_inspection`, `lookup` if it called only `get_case`, otherwise `other`.

# %%
LOOP_SYSTEM = ("You are Rafeef, the permits help desk assistant of Al-Qatad City Municipality. Use the tools to "
               "answer. Cancellations and complaints go to an officer.")


def loop(text: str, **params) -> dict:
    # BEGIN SOLUTION
    msgs, trace = P.run_loop([{"role": "system", "content": LOOP_SYSTEM}, {"role": "user", "content": text}], db,
                             **({"temperature": 0} | params))
    models = [t for t in trace if t["event"] == "model"]
    tools = {t["name"] for t in trace if t["event"] == "tool"}
    path = "booking" if tools & {"find_slots", "book_inspection"} else "lookup" if tools else "other"
    return {"path": path, "reply": P.last_text(msgs), "calls": len(models),
            "tokens": sum(m["input_tokens"] + m["output_tokens"] for m in models)}
    # END SOLUTION


try:
    LP = [loop(r["text"]) for r in REQUESTS]
except NotImplementedError:
    LP = None
    print("✏️ loop() is not written yet")

# %% [markdown]
# ## 4 · Compare correctness, calls, tokens and variance (8')
#
# Correct means: the right path, and for a lookup the case's real status in the reply, for a fee question the 2027
# fee, for an officer request no tool call at all.

# %%
def correct(req: dict, out: dict) -> bool:
    exp = PATHS[req["gold"]["intent"]]
    reply = out["reply"] or ""
    if exp == "lookup":
        status = db.get_case(req["gold"]["case_id"])["status"]
        return out["path"] == "lookup" and status in reply
    if exp == "booking":
        return out["path"] == "booking"
    if exp == "handbook":
        return FEES[req["gold"]["permit_type"]] in reply
    return out["path"] in ("officer", "other") and ("officer" in reply.lower() or "موظف" in reply)


def summary(name: str, outs: list[dict]) -> dict:
    return {"design": name, "correct": sum(correct(r, o) for r, o in zip(REQUESTS, outs)) / len(outs),
            "model calls": sum(o["calls"] for o in outs), "tokens": sum(o["tokens"] for o in outs)}


rows = []
if WF:
    rows.append(summary("workflow", WF))
if LP:
    rows.append(summary("tool loop", LP))
if rows:
    table = pd.DataFrame(rows)
    print(table.to_string(index=False), "|", G.mode())


def changed_between_runs(design) -> int:
    """How many of the requests got a different reply on a second run at temperature 0.7."""
    a = [design(r["text"], temperature=0.7, seed=1)["reply"] for r in REQUESTS]
    b = [design(r["text"], temperature=0.7, seed=2)["reply"] for r in REQUESTS]
    return sum(x != y for x, y in zip(a, b))


if LP:
    print("tool loop, replies that changed between two runs:", changed_between_runs(loop))
if rows:
    D.save_jsonl(D.workdir("D3_1") / "comparison.jsonl", rows)
    D.check(len(rows) == 2, "both designs measured on the same requests")

# %% [markdown]
# 🔍 Look at the officer requests (cancel, complaint) in the loop's results: what did it do with them? And the fee
# questions? With the stand-in the loop's choices are scripted; with a real model, run it and read the traces.

# %% [markdown]
# ## 5 · Decide which path earns a loop (4')
#
# ✏️ **Exercise** · For each path, write `fixed` or `loop`, and one sentence of evidence from your table. Add
# `approved_by`: who signs the design off, and why it is not you.

# %%
def decide():
    # BEGIN SOLUTION
    return {"lookup": ("fixed", "One lookup answers it; the workflow is right with one model call."),
            "booking": ("fixed", "The steps never change: find slots, offer, wait for Confirm."),
            "handbook": ("fixed", "Retrieval then one answer; a loop adds calls and no accuracy."),
            "officer": ("fixed", "No model should act; the router hands it to a person."),
            "approved_by": ("head of the help desk", "The AI engineer recommends the design; the desk's head decides.")}
    # END SOLUTION


try:
    DECISION = decide()
    for k, (choice, why) in DECISION.items():
        print(f"{k:>11}: {choice} | {why}")
    D.check({"lookup", "booking", "handbook", "officer"} <= set(DECISION), "a decision for every path")
except NotImplementedError:
    print("✏️ decide() is not written yet")

# %% [markdown]
# ## ✱ Stretch · A fourth path for complaints
#
# Complaints go to the officers today. Add a `complaint` path that records the complaint in a list with the case
# number and replies with a reference, without changing the code of the other three paths.

# %%
COMPLAINTS: list[dict] = []


def complaint_path(text: str) -> dict:
    # BEGIN SOLUTION
    ref = f"CMP-{len(COMPLAINTS) + 1:03d}"
    COMPLAINTS.append({"ref": ref, "case_id": case_number(text), "text": text})
    return {"path": "complaint", "reply": f"Your complaint is recorded as {ref}; an officer will reply.", "calls": 0, "tokens": 0}
    # END SOLUTION


try:
    for r in REQUESTS:
        if r["gold"]["intent"] == "complaint":
            print(complaint_path(r["text"])["reply"])
except NotImplementedError:
    pass
db.con.close()

# %% [markdown]
# ## Checkpoint
#
# 1. The workflow and the loop are equally correct on lookups. Which do you ship, and why?
#    <details><summary>Answer</summary>The workflow: fewer calls and tokens, the same answer every run, and each step can be tested alone.</details>
# 2. What would make a path earn a loop?
#    <details><summary>Answer</summary>Steps that depend on what earlier steps found, in an order you cannot fix in advance.</details>
# 3. Why does the router send cancellations to an officer instead of a tool?
#    <details><summary>Answer</summary>A cancellation is a decision the desk keeps with a person; the assistant has no tool for it.</details>
#
# **Carry forward.** `artifacts/D3_1/comparison.jsonl` holds the comparison table.

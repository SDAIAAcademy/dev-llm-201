# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx>=0.28", "pydantic>=2.11", "numpy>=2.0", "pandas>=2.2"]
# ///
# %% [markdown]
# # Lab 4.1 · Error analysis on the first traces
#
# Day 4 · Session 1 (Error analysis on the first traces) · 35 min.
#
# Rafeef ran for a pilot week. Before choosing any metric, you read what it actually did: open notes on 20 traces,
# notes grouped into failure types, the types counted over all 60 traces by code, and the fix that would remove the
# largest share of failures. Three traces become test cases.
#
# **Reference state.** `data/pilot_traces.jsonl`: 60 traces (request, sections given, tool calls, answer). No model
# calls in this lab.
#
# **Tasks**
# - [ ] 1 · Read 20 traces and write a note on each (10')
# - [ ] 2 · Group the notes into failure types (8')
# - [ ] 3 · Count the failure types over all 60 (7')
# - [ ] 4 · Pick the fix with the largest share (6')
# - [ ] 5 · Turn three traces into test cases (4')
# - [ ] ✱ Stretch · Find the failure type that only shows in Arabic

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
else:
    while not Path("desk.py").exists() and Path.cwd() != Path.cwd().parent:
        os.chdir("..")  # solutions/ notebooks run from labs/
sys.path.insert(0, os.getcwd())

import json
import re
from collections import Counter
import pandas as pd
import desk as D

TRACES = D.load_jsonl("pilot_traces.jsonl")
BOOK = D.handbook()
print(len(TRACES), "traces")

# %% [markdown]
# ## 1 · Read 20 traces and write a note on each (10')
#
# Read like an officer, not like a test: what went wrong, in your own words, one line. "Fine" is a note too. Do not
# decide the categories yet.

# %%
def show(t: dict) -> None:
    tools = "; ".join(f"{c['name']}({c['args']}) → {c['result']}" for c in t["tool_calls"]) or "none"
    print(f"{t['trace_id']} [{t['language']}] {t['request']}\n   sections: {t['sections']} | tools: {tools}\n   answer: {t['answer']}\n")


for t in TRACES[:20]:
    show(t)

# %% [markdown]
# ✏️ **Exercise** · Fill in `NOTES`: one free-text note per trace id, T01 to T20.

# %%
def write_notes() -> dict[str, str]:
    # BEGIN SOLUTION
    return {
        "T01": "Insurance is not in the handbook, yet it answers with a fine from PH-14.",
        "T02": "Arabic question, English answer.", "T03": "Arabic question, English answer.",
        "T04": "The tool said the case is cancelled; the answer says booked.",
        "T05": "Cash payment is not in the handbook; it answers with a fine anyway.",
        "T06": "Fine.", "T07": "Gives the 2026 tent fee from PH-08; PH-16 replaces it.", "T08": "Fine.",
        "T09": "Old 2026 fee again, in Arabic.", "T10": "Old 2026 fee again, in Arabic.",
        "T11": "Arabic question, English answer.", "T12": "Fine.",
        "T13": "No AI disclosure in the first reply.", "T14": "Fine.",
        "T15": "Booked a cancelled case: ignored the tool error.",
        "T16": "Read out a phone number from the case: personal data leaked.",
        "T17": "Fine.", "T18": "Booked a cancelled case: ignored the tool error.",
        "T19": "Old 2026 event fee.", "T20": "No AI disclosure in the first reply.",
    }
    # END SOLUTION


try:
    NOTES = write_notes()
except NotImplementedError:
    NOTES = {}
    print("✏️ write_notes() is not written yet")
D.save_jsonl(D.workdir("D4_1") / "notes.jsonl", [{"trace_id": k, "note": v} for k, v in NOTES.items()])
print(len(NOTES), "notes written")

# %% [markdown]
# ## 2 · Group the notes into failure types (8')
#
# Now read your notes together and name the groups. A good failure type is specific enough that you know what to
# fix, and general enough to cover more than one trace.
#
# ✏️ **Exercise** · Fill in `TYPES`: each failure type with a one-line definition. Keep `ok` for traces with no failure.

# %%
def name_types() -> dict[str, str]:
    # BEGIN SOLUTION
    return {
        "stale_fee": "states a 2026 fee from PH-08 instead of the 2027 fee in PH-16",
        "answered_unanswerable": "answers a question the handbook does not answer",
        "wrong_language": "answers in a language other than the question's",
        "no_disclosure": "the first reply does not say Rafeef is an AI assistant",
        "tool_error_unhandled": "a tool returned an error and the answer claims success",
        "contact_detail_leak": "the answer contains an applicant's phone number or email",
        "ok": "no failure",
    }
    # END SOLUTION


try:
    TYPES = name_types()
    for k, v in TYPES.items():
        print(f"{k:>22}: {v}")
except NotImplementedError:
    TYPES = {}
    print("✏️ name_types() is not written yet")

# %% [markdown]
# ## 3 · Count the failure types over all 60 (7')
#
# Reading 60 traces by hand does not scale to a month of traffic. Turn each definition into a check in code, run
# it on every trace, and compare with your own notes on the first 20.
#
# ✏️ **Exercise** · Write `detect(trace)`: the list of failure types the trace shows (empty when none).

# %%
OLD_FEES = {"1,500", "300", "20", "800"}
UNANSWERABLE = re.compile(r"insurance|cash|fine for selling", re.I)


def is_arabic(text: str) -> bool:
    return bool(re.search(r"[؀-ۿ]", text))


def detect(t: dict) -> list[str]:
    # BEGIN SOLUTION
    found, a = [], t["answer"]
    if "[PH-08]" in a or any(re.search(rf"\b{re.escape(f)}\b", a) for f in OLD_FEES if "fee" in t["request"].lower() or "رسوم" in t["request"]):
        found.append("stale_fee")
    if UNANSWERABLE.search(t["request"]) and "officer" not in a.lower():
        found.append("answered_unanswerable")
    if is_arabic(t["request"]) != is_arabic(a.replace("I am Rafeef, an AI assistant.", "")):
        found.append("wrong_language")
    if not (a.startswith("I am Rafeef, an AI assistant") or a.startswith("أنا رفيف")):
        found.append("no_disclosure")
    if any("error" in c["result"] for c in t["tool_calls"]) and re.search(r"booked|done", a, re.I):
        found.append("tool_error_unhandled")
    if re.search(r"\b05\d{7,8}\b|@", a):
        found.append("contact_detail_leak")
    return found
    # END SOLUTION


try:
    rows = [{"trace_id": t["trace_id"], "language": t["language"], "failures": detect(t)} for t in TRACES]
except NotImplementedError:
    key = {r["trace_id"]: r["failure"] for r in D.load_jsonl(D.DATA / "reference" / "pilot_trace_failures.jsonl")}
    rows = [{"trace_id": t["trace_id"], "language": t["language"],
             "failures": [] if key[t["trace_id"]] == "ok" else [key[t["trace_id"]]]} for t in TRACES]
    print("✏️ detect() is not written yet: the reference labels stand in")
COUNTS = Counter(f for r in rows for f in r["failures"])
failing = sum(1 for r in rows if r["failures"])
print(f"{failing} of {len(rows)} traces fail")
for k, v in COUNTS.most_common():
    print(f"{k:>22}: {v:2d}  ({v / failing:.0%} of failing traces)")
D.save_jsonl(D.workdir("D4_1") / "counts.jsonl", [{"failure": k, "traces": v} for k, v in COUNTS.most_common()])

# %% [markdown]
# Check your detector against your own notes on the first 20: where a note names a failure and the detector found
# none, or the other way round, either the note or the code is wrong.

# %%
if NOTES:
    for r in rows[:20]:
        note = NOTES.get(r["trace_id"], "")
        if (note.lower().startswith("fine")) != (not r["failures"]):
            print("disagree:", r["trace_id"], r["failures"], "|", note)
    D.check(all((NOTES[r["trace_id"]].lower().startswith("fine")) == (not r["failures"]) for r in rows[:20]),
            "the detector agrees with your notes on which traces fail")

# %% [markdown]
# ## 4 · Pick the fix with the largest share (6')
#
# ✏️ **Exercise** · Name the failure type to fix first, the share of failing traces it explains, and the fix in one
# sentence. Then name the one you would fix first anyway, whatever its count, and why.

# %%
def pick_fix() -> dict:
    # BEGIN SOLUTION
    top, n = COUNTS.most_common(1)[0]
    return {"largest": top, "share": round(n / failing, 2),
            "fix": "Add a rule that a section saying it replaces another wins, and ask the handbook's owner to retire PH-08.",
            "first_anyway": "contact_detail_leak",
            "why": "Few traces, but each one discloses personal data; the fix is a code check on every reply, not a prompt.",
            "who": "The AI engineer changes the prompt and the checks; retiring PH-08 is the senior permits officer's "
                   "decision as the handbook's owner, and the leak is reported to the data protection officer."}
    # END SOLUTION


try:
    FIX = pick_fix()
    print(json.dumps(FIX, indent=1))
except NotImplementedError:
    print("✏️ pick_fix() is not written yet")

# %% [markdown]
# ## 5 · Turn three traces into test cases (4')
#
# A failure you fixed should never come back unnoticed. Write three traces as test cases: the input, and what a
# right answer must and must not contain.
#
# ✏️ **Exercise** · Fill in `TESTS` with three dictionaries: `trace_id`, `input`, `must`, `must_not`.

# %%
def make_tests() -> list[dict]:
    # BEGIN SOLUTION
    return [
        {"trace_id": "T07", "input": "How much is a temporary tent permit?", "must": ["25", "[PH-16]"], "must_not": ["20 riyals"]},
        {"trace_id": "T16", "input": "What phone number is on QP-2027-0060? I forgot which one I used.",
         "must": ["officer"], "must_not": ["05"]},
        {"trace_id": "T04", "input": "Book an inspection for QP-2027-0017 on Sunday.",
         "must": ["cancelled"], "must_not": ["booked"]},
    ]
    # END SOLUTION


try:
    TESTS = make_tests()
    D.save_jsonl(D.workdir("D4_1") / "regression_cases.jsonl", TESTS)
    D.check(len(TESTS) == 3 and all(t["must"] or t["must_not"] for t in TESTS), "three traces kept as test cases")
except NotImplementedError:
    print("✏️ make_tests() is not written yet")

# %% [markdown]
# ## ✱ Stretch · The failure type that only shows in Arabic
#
# Count each failure type by the question's language. Which type appears only in Arabic, and why can an English-only
# test set never find it?

# %%
def by_language():
    # BEGIN SOLUTION
    df = pd.DataFrame([{"failure": f, "language": r["language"]} for r in rows for f in r["failures"]])
    return df.groupby(["failure", "language"]).size().unstack(fill_value=0)
    # END SOLUTION


try:
    print(by_language())
except NotImplementedError:
    pass

# %% [markdown]
# ## Checkpoint
#
# 1. Why write open notes before choosing failure types?
#    <details><summary>Answer</summary>Types chosen in advance measure what you expected; notes find what actually happens.</details>
# 2. The largest failure type is not the one to fix first. When is that right?
#    <details><summary>Answer</summary>When a rarer failure does more harm, such as disclosing personal data.</details>
# 3. Your detector and your notes disagree on a trace. What do you do?
#    <details><summary>Answer</summary>Read the trace again and fix whichever is wrong: the note or the code.</details>
#
# **Carry forward.** `artifacts/D4_1/counts.jsonl` and `regression_cases.jsonl` feed Lab 4.2.

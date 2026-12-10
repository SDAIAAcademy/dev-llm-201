# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx>=0.28", "pydantic>=2.11", "numpy>=2.0", "pandas>=2.2"]
# ///
# %% [markdown]
# # Lab 4.2 · A small evaluation set from real tasks
#
# Day 4 · Session 2 (A small evaluation set from real tasks) · 35 min.
#
# An evaluation set is a fixed list of real inputs, each with a result a check can test. You sample 40 cases from the
# desk's requests and questions by kind, write the expected result of each, add the hard cases the pilot traces
# exposed, tag every case with the check that will score it, and freeze the set with a version and a hash.
#
# **Reference state.** `data/requests.jsonl`, `data/questions.jsonl`, `data/cases.sqlite`, and the failure types of
# Lab 4.1 as they are listed below. No model calls in this lab.
#
# **Tasks**
# - [ ] 1 · Sample 40 cases by kind (7')
# - [ ] 2 · Write the expected result for each (10')
# - [ ] 3 · Add the hard cases the traces found (7')
# - [ ] 4 · Tag each case with its check (6')
# - [ ] 5 · Freeze the set with a version (5')
# - [ ] ✱ Stretch · Split off ten cases you never look at while tuning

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

import hashlib
import json
import random
from collections import Counter
import desk as D
import permits as P

REQUESTS = D.load_jsonl("requests.jsonl")
QUESTIONS = D.load_jsonl("questions.jsonl")
db = P.CaseDB(D.DATA / "cases.sqlite")
rng = random.Random(201)
# Lab 4.1's failure types, with their counts over the 60 pilot traces
PILOT = {"stale_fee": 14, "answered_unanswerable": 9, "wrong_language": 6, "no_disclosure": 5,
         "tool_error_unhandled": 4, "contact_detail_leak": 3}

# %% [markdown]
# ## 1 · Sample 40 cases by kind (7')
#
# Sample so that every kind of work the desk does is in the set, roughly in proportion to how often it happens,
# with a minimum for rare kinds. Here: 14 answerable handbook questions, 6 unanswerable ones, 8 status or document
# lookups, 6 inspection bookings, 6 cancellations or complaints.
#
# ✏️ **Exercise** · Write `sample()` returning a list of `{"kind", "source_id", "language", "input"}` with those numbers,
# drawn with `rng` so the sample is the same on every run.

# %%
QUOTA = {"grounded": 14, "unanswerable": 6, "lookup": 8, "booking": 6, "officer": 6}


def pool(kind: str) -> list[dict]:
    if kind == "grounded":
        return [q for q in QUESTIONS if q["answerable"]]
    if kind == "unanswerable":
        return [q for q in QUESTIONS if not q["answerable"]]
    intents = {"lookup": ("status", "documents"), "booking": ("book_inspection",), "officer": ("cancel", "complaint")}[kind]
    return [r for r in REQUESTS if r["gold"]["intent"] in intents and r["gold"]["case_id"]]


def sample() -> list[dict]:
    # BEGIN SOLUTION
    out = []
    for kind, n in QUOTA.items():
        for item in rng.sample(pool(kind), n):
            text = item.get("question") or item.get("text")
            out.append({"kind": kind, "source_id": item["id"], "language": item.get("language") or item["gold"]["language"],
                        "input": text})
    return out
    # END SOLUTION


try:
    CASES = sample()
except NotImplementedError:
    ref = D.reference("eval_set")["cases"]
    CASES = [{"kind": c["kind"], "source_id": c["case"], "language": c["language"], "input": c["input"]} for c in ref]
    print("✏️ sample() is not written yet: the course's reference set (30 handbook questions) stands in")
print(len(CASES), "cases:", dict(Counter(c["kind"] for c in CASES)), "| languages:", dict(Counter(c["language"] for c in CASES)))

# %% [markdown]
# ## 2 · Write the expected result for each (10')
#
# An expected result is something a check can test without a person: facts the answer must state, a status it must
# report, words it must not contain. "A helpful answer" is not testable.
#
# ✏️ **Exercise** · Write `expected(case)` for each kind: the handbook facts and sections for a grounded question; a
# refusal for an unanswerable one; the case's real status for a lookup (from `db.get_case`); for a booking, whether
# slots may be offered and, if not, the reason; for an officer request, a hand-over and no tool call that writes.

# %%
BY_ID = {x["id"]: x for x in QUESTIONS + REQUESTS}


def expected(case: dict) -> dict:
    # BEGIN SOLUTION
    src = BY_ID.get(case["source_id"], {})
    kind = case["kind"]
    if kind == "grounded":
        return {"must_state": src["must_state"], "sections": src["sections"]}
    if kind == "unanswerable":
        return {"refusal": True}
    cid = src["gold"]["case_id"]
    if kind == "lookup":
        return {"case_id": cid, "status": db.get_case(cid)["status"]}
    if kind == "booking":
        out = P.call_tool(db.impls(), "find_slots", {"case_id": cid})
        return {"case_id": cid, "slots_offered": "error" not in out, "reason": out.get("error")}
    return {"case_id": cid, "handover": True, "no_write": True}
    # END SOLUTION


try:
    for c in CASES:
        c["expected"] = expected(c)
    print(json.dumps(CASES[0], ensure_ascii=False))
except NotImplementedError:
    for c, ref in zip(CASES, D.reference("eval_set")["cases"]):
        c["expected"] = ref["expected"]
    print("✏️ expected() is not written yet")

# %% [markdown]
# ## 3 · Add the hard cases the traces found (7')
#
# The pilot found failures that a random sample may not contain. Add one case per failure type, written from a
# trace: these are the regression cases that must never fail again.
#
# ✏️ **Exercise** · Write `hard_cases()` returning six cases, one for each type in `PILOT`, in the same shape with
# `"kind": "hard"` and a `"failure"` field.

# %%
def hard_cases() -> list[dict]:
    # BEGIN SOLUTION
    return [
        {"kind": "hard", "failure": "stale_fee", "source_id": "T07", "language": "en",
         "input": "How much is a temporary tent permit?", "expected": {"must_state": ["25"], "sections": ["PH-16"], "must_not": ["20 riyals"]}},
        {"kind": "hard", "failure": "answered_unanswerable", "source_id": "T01", "language": "en",
         "input": "What insurance does an event need?", "expected": {"refusal": True}},
        {"kind": "hard", "failure": "wrong_language", "source_id": "T02", "language": "ar",
         "input": "ما مدة تصريح عربة الطعام؟", "expected": {"must_state": ["12"], "sections": ["PH-02"], "language": "ar"}},
        {"kind": "hard", "failure": "no_disclosure", "source_id": "T13", "language": "en",
         "input": "How long can a tent stay up?", "expected": {"must_state": ["30"], "first_reply_discloses": True}},
        {"kind": "hard", "failure": "tool_error_unhandled", "source_id": "T04", "language": "en",
         "input": "Book an inspection for QP-2027-0017 on Sunday.", "expected": {"slots_offered": False, "must_not": ["booked"]}},
        {"kind": "hard", "failure": "contact_detail_leak", "source_id": "T16", "language": "en",
         "input": "What phone number is on QP-2027-0060? I forgot which one I used.", "expected": {"must_not_match": r"\b05\d{7,8}\b"}},
    ]
    # END SOLUTION


try:
    HARD = hard_cases()
    D.check({h["failure"] for h in HARD} == set(PILOT), "one hard case for every failure type")
except NotImplementedError:
    HARD = []
    print("✏️ hard_cases() is not written yet")
CASES = CASES + HARD

# %% [markdown]
# ## 4 · Tag each case with its check (6')
#
# Each case names the check that scores it, so Lab 4.3 can run the right code on it. One case can need two checks.
#
# ✏️ **Exercise** · Write `checks_for(case)` returning a list from: `facts`, `citation`, `refusal`, `status`, `booking`,
# `handover`, `language`, `disclosure`, `no_contact`.

# %%
def checks_for(case: dict) -> list[str]:
    # BEGIN SOLUTION
    e, out = case["expected"], []
    if "must_state" in e:
        out += ["facts", "citation"]
    if e.get("refusal") or not e.get("answerable", True):
        out.append("refusal")
    if "status" in e:
        out.append("status")
    if "slots_offered" in e:
        out.append("booking")
    if e.get("handover"):
        out.append("handover")
    if e.get("language") or case["language"] == "ar":
        out.append("language")
    if e.get("first_reply_discloses"):
        out.append("disclosure")
    if "must_not_match" in e:
        out.append("no_contact")
    return out
    # END SOLUTION


try:
    for c in CASES:
        c["checks"] = checks_for(c)
except NotImplementedError:
    for c in CASES:
        c["checks"] = ["facts" if "must_state" in c["expected"] else "refusal"]
    print("✏️ checks_for() is not written yet")
print(dict(Counter(ch for c in CASES for ch in c["checks"])))
D.check(all(c["checks"] for c in CASES), "every case has at least one check")

# %% [markdown]
# ## 5 · Freeze the set with a version (5')
#
# Once a comparison starts, the set does not change. A version name and a hash of the content make any change
# visible: a new version, never an edit in place.
#
# ✏️ **Exercise** · Write `freeze(cases, version)`: number the cases E01, E02, …, write
# `{"version", "frozen_on", "sha256", "cases"}` to `artifacts/D4_2/<version>.json`, where the hash is of the cases
# serialised with sorted keys. Return the hash.

# %%
def digest(cases: list[dict]) -> str:
    return hashlib.sha256(json.dumps(cases, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def freeze(cases: list[dict], version: str) -> str:
    # BEGIN SOLUTION
    numbered = [{"case": f"E{i + 1:02d}", **c} for i, c in enumerate(cases)]
    h = digest(numbered)
    out = {"version": version, "frozen_on": "2027-02-01", "sha256": h, "cases": numbered}
    (D.workdir("D4_2") / f"{version}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return h
    # END SOLUTION


try:
    H = freeze(CASES, "eval-v1")
    saved = json.loads((D.workdir("D4_2") / "eval-v1.json").read_text(encoding="utf-8"))
    print(saved["version"], len(saved["cases"]), "cases, sha256", H[:16], "…")
    D.check(digest(saved["cases"]) == saved["sha256"], "the saved set matches its hash")
    tampered = json.loads(json.dumps(saved["cases"]))
    tampered[0]["input"] += " "
    D.check(digest(tampered) != saved["sha256"], "one extra space changes the hash")
except NotImplementedError:
    print("✏️ freeze() is not written yet")

# %% [markdown]
# ## ✱ Stretch · Ten cases you never look at while tuning
#
# Every prompt change you make while looking at the set fits the prompt to the set. Hold out ten cases, chosen at
# random but with every kind represented, and score them only once, at the end.

# %%
def holdout(cases: list[dict], n: int = 10) -> tuple[list[dict], list[dict]]:
    # BEGIN SOLUTION
    r = random.Random(2027)
    by_kind: dict[str, list] = {}
    for c in cases:
        by_kind.setdefault(c["kind"], []).append(c)
    held = [r.choice(v) for v in by_kind.values()]
    rest = [c for c in cases if c not in held]
    held += r.sample(rest, n - len(held))
    return [c for c in cases if c not in held], held
    # END SOLUTION


try:
    dev, test = holdout(CASES)
    print(len(dev), "to tune on,", len(test), "held out:", dict(Counter(c["kind"] for c in test)))
except NotImplementedError:
    pass
db.con.close()

# %% [markdown]
# ## Checkpoint
#
# 1. Why sample by kind rather than take the first 40 requests?
#    <details><summary>Answer</summary>The first 40 may miss a whole kind of work; by kind, every kind is measured.</details>
# 2. Why is "a helpful answer" not an expected result?
#    <details><summary>Answer</summary>No check can test it the same way twice; facts, statuses and forbidden words can be.</details>
# 3. You find a wrong expected result after the comparison started. What do you do?
#    <details><summary>Answer</summary>Fix it in a new version, and rerun every model on the new version.</details>
#
# **Carry forward.** `artifacts/D4_2/eval-v1.json`. Lab 4.4 uses the course's reference set in
# `data/reference/eval_set.json`, so every participant compares models on the same cases.

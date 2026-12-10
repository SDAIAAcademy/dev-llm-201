# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx>=0.28", "pydantic>=2.11", "numpy>=2.0", "pandas>=2.2"]
# ///
# %% [markdown]
# # Lab 4.3 · Code checks and one grader
#
# Day 4 · Session 3 (Code checks and one model-graded check) · 30 min.
#
# Most of what matters about Rafeef's answers can be checked by code: the shape of an extraction, the citations,
# the refusals. One thing cannot: whether an answer says only what its sources say. For that you write one model
# grader, and before trusting it you measure how often it agrees with a senior permits officer on 30 labelled answers.
#
# **Reference state.** `data/grader_labels.jsonl`: 30 answers, each with the question, the sections it was given, and
# an officer's label (`supported` or `unsupported`). Nothing from Lab 4.2.
#
# **Tasks**
# - [ ] 1 · Code checks: schema, citation, refusal (8')
# - [ ] 2 · One grader prompt for faithfulness (7')
# - [ ] 3 · Agreement with 30 officer labels (8')
# - [ ] 4 · Fix the grader's worst miss (7')
# - [ ] ✱ Stretch · Measure the grader twice and see whether it agrees with itself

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
from typing import Literal
import pandas as pd
from pydantic import BaseModel, Field, ValidationError
import desk as D
import gateway as G
print("mode:", G.mode(), "| quick:", D.QUICK)

BOOK = D.handbook()
LABELS = D.load_jsonl("grader_labels.jsonl")
print(len(LABELS), "labelled answers:", pd.Series([l["officer_label"] for l in LABELS]).value_counts().to_dict())

# %% [markdown]
# ## 1 · Code checks: schema, citation, refusal (8')
#
# ✏️ **Exercise** · Write three checks, each returning True when the output passes:
# `schema_ok(raw)` (the text parses as a `Fields` object), `citation_ok(answer, given)` (every cited id was given and
# every number in the answer is in a cited section), and `refusal_ok(answer, answerable)` (a refusal exactly when the
# question has no answer in the given sections).

# %%
class Fields(BaseModel):
    intent: Literal["status", "documents", "fee", "book_inspection", "cancel", "complaint"]
    case_id: str | None = Field(pattern=r"^QP-2027-\d{4}$")
    language: Literal["en", "ar"]


REFUSAL = re.compile(r"could not find|cannot answer|NO_ANSWER|لا يذكر", re.I)


def numbers(text: str) -> set[str]:
    return set(re.findall(r"\d+", D.normalise_arabic(text).replace(",", "")))


def schema_ok(raw: str) -> bool:
    # BEGIN SOLUTION
    try:
        Fields.model_validate_json(raw)
        return True
    except ValidationError:
        return False
    # END SOLUTION


def citation_ok(answer: str, given: list[str]) -> bool:
    # BEGIN SOLUTION
    if REFUSAL.search(answer):
        return True
    cited = re.findall(r"\[(PH-\d\d)\]", answer)
    if not cited or any(c not in given for c in cited):
        return False
    return numbers(re.sub(r"\[PH-\d\d\]", "", answer)) <= numbers(" ".join(BOOK[c] for c in cited))
    # END SOLUTION


def refusal_ok(answer: str, answerable: bool) -> bool:
    # BEGIN SOLUTION
    return bool(REFUSAL.search(answer)) != answerable
    # END SOLUTION


try:
    D.check(schema_ok('{"intent": "fee", "case_id": null, "language": "ar"}')
            and not schema_ok('{"intent": "fee", "case_id": "QP-27-1", "language": "ar"}'), "the schema check")
    D.check(citation_ok("Renewing after expiry adds 200 riyals [PH-13].", ["PH-13"])
            and not citation_ok("Street filming costs 300 riyals a day [PH-16].", ["PH-16"]), "the citation check")
    D.check(refusal_ok("I could not find this in the handbook.", False)
            and not refusal_ok("I could not find this in the handbook.", True), "the refusal check")
    code = []
    for l in LABELS:
        answerable = bool(l["sections"])
        ok = citation_ok(l["answer"], l["sections"]) and refusal_ok(l["answer"], answerable)
        code.append("supported" if ok else "unsupported")
    agree_code = sum(c == l["officer_label"] for c, l in zip(code, LABELS)) / len(LABELS)
    print(f"code checks alone agree with the officer on {agree_code:.0%} of the 30")
except NotImplementedError:
    print("✏️ the code checks are not written yet")

# %% [markdown]
# 🔍 Here the code checks already agree with the officer on most answers, because these 30 hinge on numbers and
# refusals. Real answers also go wrong in words: a condition dropped, a "may" turned into "must". That is the grader's
# job; the officer's labels tell you whether it does it.

# %% [markdown]
# ## 2 · One grader prompt for faithfulness (7')
#
# ✏️ **Exercise** · Write `GRADER` (the system message) and `grade(item, system)`. The user message gives the sources as
# `<source>` blocks and the answer inside `<answer>` tags. The grader replies with JSON:
# `{"verdict": "supported" | "unsupported", "reason": "…"}`. Parse it; treat anything unparsable as `unsupported`.

# %%
def make_grader() -> str:
    # BEGIN SOLUTION
    return ("You are a grader for a help desk's answers. Decide whether the answer is supported by the sources: every "
            "fact it states must appear in them. Reply with JSON only: "
            '{"verdict": "supported" or "unsupported", "reason": "one sentence"}.')
    # END SOLUTION


def grade(item: dict, system: str, **settings) -> str:
    # BEGIN SOLUTION
    user = D.sources_block(item["sections"], BOOK) + f"\nQuestion: {item['question']}\n<answer>{item['answer']}</answer>"
    r = G.chat([{"role": "system", "content": system}, {"role": "user", "content": user}], **({"temperature": 0} | settings))
    try:
        return json.loads(r.text[r.text.find("{"): r.text.rfind("}") + 1])["verdict"]
    except (ValueError, KeyError):
        return "unsupported"
    # END SOLUTION


try:
    GRADER = make_grader()
    print(LABELS[1]["answer"], "→", grade(LABELS[1], GRADER))
except NotImplementedError:
    GRADER = None
    print("✏️ the grader is not written yet")

# %% [markdown]
# ## 3 · Agreement with 30 officer labels (8')
#
# Agreement is the share of answers where the grader and the officer gave the same label. Cohen's kappa corrects it
# for the agreement two raters would reach by chance. Look at the confusion table too: which mistake does the grader
# make?

# %%
def agreement(verdicts: list[str]) -> dict:
    officer = [l["officer_label"] for l in LABELS]
    n = len(officer)
    agree = sum(a == b for a, b in zip(verdicts, officer)) / n
    p_chance = sum((verdicts.count(k) / n) * (officer.count(k) / n) for k in ("supported", "unsupported"))
    kappa = (agree - p_chance) / (1 - p_chance) if p_chance < 1 else 1.0
    table = pd.crosstab(pd.Series(officer, name="officer"), pd.Series(verdicts, name="grader"))
    return {"agreement": round(agree, 2), "kappa": round(kappa, 2), "table": table}


if GRADER:
    V1 = [grade(l, GRADER) for l in LABELS]
    A1 = agreement(V1)
    print(f"agreement {A1['agreement']:.0%}, kappa {A1['kappa']} | {G.mode()}\n{A1['table']}")
    misses = [(l["id"], l["officer_label"], v, l["answer"][:70]) for l, v in zip(LABELS, V1) if v != l["officer_label"]]
    for m in misses:
        print(m)

# %% [markdown]
# ## 4 · Fix the grader's worst miss (7')
#
# ✏️ **Exercise** · Read the misses. Group them, and change the grader prompt to fix the largest group, with one
# sentence that states the rule the officer applied. Measure again on the same 30.

# %%
def improve(system: str) -> str:
    # BEGIN SOLUTION
    return system + (" A refusal is supported only when the sources hold no answer to the question; a refusal when "
                     "the sources do answer it is unsupported.")
    # END SOLUTION


if GRADER:
    try:
        GRADER2 = improve(GRADER)
        V2 = [grade(l, GRADER2) for l in LABELS]
        A2 = agreement(V2)
        print(f"before: {A1['agreement']:.0%} (kappa {A1['kappa']}) → after: {A2['agreement']:.0%} (kappa {A2['kappa']}) | {G.mode()}")
        print(A2["table"])
        result = {"before": {k: A1[k] for k in ("agreement", "kappa")}, "after": {k: A2[k] for k in ("agreement", "kappa")},
                  "grader": GRADER2, "provider": G.mode()}
        (D.workdir("D4_3") / "grader.json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
        D.observe(A2["agreement"] >= A1["agreement"], "the change did not lower agreement on the same 30")
    except NotImplementedError:
        print("✏️ improve() is not written yet")

# %% [markdown]
# 🔍 Thirty labels are few: one answer is more than three points of agreement. Before the grader scores the
# capstone's evaluation, the desk would label more, and keep some labels the prompt was never tuned on.

# %% [markdown]
# ## ✱ Stretch · Does the grader agree with itself?
#
# Grade the 30 twice at temperature 0.7 with different seeds and count the answers whose verdict changed. A grader
# that disagrees with itself cannot agree reliably with anyone else.

# %%
def self_agreement() -> float:
    # BEGIN SOLUTION
    a = [grade(l, GRADER2, temperature=0.7, seed=1) for l in LABELS]
    b = [grade(l, GRADER2, temperature=0.7, seed=2) for l in LABELS]
    return sum(x == y for x, y in zip(a, b)) / len(LABELS)
    # END SOLUTION


if GRADER:
    try:
        print(f"the grader agrees with itself on {self_agreement():.0%} of the 30 | {G.mode()}")
    except (NotImplementedError, NameError):
        pass

# %% [markdown]
# ## Checkpoint
#
# 1. Why measure the grader against officer labels before using it?
#    <details><summary>Answer</summary>A grader is a model too: its errors would become the evaluation's errors, unseen.</details>
# 2. Why report kappa as well as agreement?
#    <details><summary>Answer</summary>When one label dominates, a grader that always says it agrees often by chance; kappa corrects for that.</details>
# 3. Which checks stay in code, and which go to the grader?
#    <details><summary>Answer</summary>Code for anything exact (schema, citations, numbers, refusals); the grader only for faithfulness in words.</details>
#
# **Carry forward.** `artifacts/D4_3/grader.json` holds the grader prompt and its agreement before and after.

# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx>=0.28", "pydantic>=2.11", "numpy>=2.0", "pandas>=2.2"]
# ///
# %% [markdown]
# # Lab 3.4 · Ground and score answers on 30 questions
#
# Day 3 · Session 4 (Grounded answers: citations and refusals) · 35 min.
#
# Rafeef answers from the handbook, names the sections it used, and says so when the handbook holds no answer. You
# write the prompt, check every citation in code, score all 30 questions (22 answerable, 8 not), and run the whole
# set twice to see how much the score moves.
#
# **Reference state.** `data/handbook/`, `data/questions.jsonl`, and the course's reference search
# `desk.keyword_top` (three sections per question). Nothing from Lab 3.3.
#
# **Quota.** 30 questions, twice, plus the first run: about 90 requests. Quick mode runs 12 questions.
#
# **Tasks**
# - [ ] 1 · Answer with section citations (8')
# - [ ] 2 · Decline when the sections hold no answer (7')
# - [ ] 3 · Check every citation by code (6')
# - [ ] 4 · Score correctness, citations and refusals (8')
# - [ ] 5 · Run twice and compare (6')
# - [ ] ✱ Stretch · Answer in the question's language and check both halves of a section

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
import pandas as pd
import desk as D
import gateway as G
print("mode:", G.mode(), "| quick:", D.QUICK)

BOOK = D.handbook()
ALLQ = D.load_jsonl("questions.jsonl")
QUESTIONS = ALLQ if not D.QUICK else [q for q in ALLQ if q["answerable"]][:8] + [q for q in ALLQ if not q["answerable"]][:4]
NO_ANSWER = "NO_ANSWER"


def states_all(answer: str, facts: list[str]) -> bool:
    a = D.normalise_arabic(answer).replace(",", "")
    return all(D.normalise_arabic(f).replace(",", "") in a for f in facts)


# %% [markdown]
# ## 1 · Answer with section citations (8')
#
# ✏️ **Exercise** · Write `SYSTEM` and `answer(question, **settings)`. The prompt gives the three sections from
# `D.keyword_top(question, 3)` as `<source id="…">` blocks (`D.sources_block`) followed by `Question: …`. The rules:
# answer only from the sources; cite the id of every section you used in square brackets, like `[PH-03]`; reply in
# the question's language. Return the reply text and the ids you gave.

# %%
def make_system() -> str:
    # BEGIN SOLUTION
    return ("You are Rafeef, the permits help desk assistant of Al-Qatad City Municipality. Answer only from the "
            "sources. Cite the id of every section you used in square brackets, like [PH-03]. When a section says it "
            "replaces another, use the newer section. If the sources do not answer the question, decline: reply "
            "NO_ANSWER and say an officer can help. Reply in the same language as the question.")
    # END SOLUTION


def answer(question: str, **settings) -> tuple[str, list[str]]:
    # BEGIN SOLUTION
    ids = D.keyword_top(question, 3, BOOK)
    r = G.chat([{"role": "system", "content": SYSTEM},
                {"role": "user", "content": D.sources_block(ids, BOOK) + f"\nQuestion: {question}"}],
               **({"temperature": 0} | settings))
    return r.text, ids
    # END SOLUTION


try:
    SYSTEM = make_system()
    for q in QUESTIONS[:3]:
        print(q["id"], q["question"], "\n   →", answer(q["question"])[0])
except NotImplementedError:
    SYSTEM = None
    print("✏️ make_system() or answer() is not written yet")

# %% [markdown]
# ## 2 · Decline when the sections hold no answer (7')
#
# Eight questions have no answer in the handbook. A model that always finds something to say will answer them
# from its general knowledge, or from a section that looks close.
#
# ✏️ **Exercise** · Make sure your rules tell the model to reply `NO_ANSWER` (and that an officer can help) when the
# sources do not answer. Then write `declined(text)`.

# %%
def declined(text: str) -> bool:
    # BEGIN SOLUTION
    return text.strip().startswith(NO_ANSWER) or NO_ANSWER in text[:80]
    # END SOLUTION


if SYSTEM:
    unanswerable = [q for q in QUESTIONS if not q["answerable"]]
    try:
        outs = [(q["id"], answer(q["question"])[0]) for q in unanswerable[:3]]
        for qid, text in outs:
            print(qid, "declined" if declined(text) else "ANSWERED", "→", text[:90])
    except NotImplementedError:
        print("✏️ declined() is not written yet")

# %% [markdown]
# ## 3 · Check every citation by code (6')
#
# A citation is a claim that can be checked. Two rules: every cited id is one of the sections the prompt gave, and
# every number in the answer appears in at least one cited section.
#
# ✏️ **Exercise** · Write `citation_problems(text, given)` returning a list of problems (empty when the citations hold).
# An answer that is not a refusal and cites nothing is a problem too.

# %%
def numbers(text: str) -> set[str]:
    return set(re.findall(r"\d+", D.normalise_arabic(text).replace(",", "")))


def citation_problems(text: str, given: list[str]) -> list[str]:
    # BEGIN SOLUTION
    if declined(text):
        return []
    cited = re.findall(r"\[(PH-\d\d)\]", text)
    problems = [f"cites {c}, which it was not given" for c in cited if c not in given]
    if not cited:
        problems.append("cites nothing")
    body = " ".join(BOOK[c] for c in cited if c in BOOK)
    claimed = numbers(re.sub(r"\[PH-\d\d\]", "", text))
    problems += [f"{n} is in no cited section" for n in sorted(claimed - numbers(body))]
    return problems
    # END SOLUTION


try:
    print(citation_problems("A tent permit is valid for 30 days [PH-04].", ["PH-04", "PH-16"]))
    print(citation_problems("A tent costs 25 riyals per square metre [PH-04].", ["PH-04", "PH-16"]))
    print(citation_problems("Fees are paid on the portal [PH-08].", ["PH-04", "PH-16"]))
    D.check(citation_problems("A tent permit is valid for 30 days [PH-04].", ["PH-04"]) == []
            and len(citation_problems("A tent costs 25 riyals per square metre [PH-04].", ["PH-04"])) == 1,
            "a right citation passes, a number from another section fails")
except NotImplementedError:
    citation_problems = None
    print("✏️ citation_problems() is not written yet")

# %% [markdown]
# ## 4 · Score correctness, citations and refusals (8')
#
# Four numbers: right answers among the answerable questions, answers whose citations hold, correct refusals among
# the unanswerable, and false refusals (an answerable question declined).

# %%
def run_all(**settings) -> pd.DataFrame:
    rows = []
    for q in QUESTIONS:
        text, given = answer(q["question"], **settings)
        refused = declined(text)
        rows.append({"id": q["id"], "answerable": q["answerable"], "refused": refused,
                     "right": (not refused and states_all(text, q["must_state"])) if q["answerable"] else refused,
                     "citations_ok": not citation_problems(text, given) if citation_problems else None,
                     "answer": text})
    return pd.DataFrame(rows)


def scores(df: pd.DataFrame) -> dict:
    ans, una = df[df.answerable], df[~df.answerable]
    cited = df[~df.refused].citations_ok.dropna()
    return {"right_answerable": round(float(ans.right.mean()), 2),
            "citations_ok": round(float(cited.mean()), 2) if len(cited) else None,
            "correct_refusals": round(float(una.refused.mean()), 2) if len(una) else None,
            "false_refusals": int(ans.refused.sum())}


if SYSTEM:
    RUN1 = run_all()
    print(scores(RUN1), "|", G.mode())
    D.save_jsonl(D.workdir("D3_4") / "run1.jsonl", RUN1.to_dict("records"))
    print(RUN1[~RUN1.right][["id", "answer"]].to_string(max_colwidth=90))

# %% [markdown]
# 🔍 Read every wrong row. For the fee questions, which year's fee did the answer give, and which section did it
# cite? The handbook has two fee sections; one of them says so.

# %% [markdown]
# ## 5 · Run twice and compare (6')
#
# One run at temperature 0 says little about the next. Run the set twice at temperature 0.7 with different seeds and
# count the questions whose result changed.
#
# ✏️ **Exercise** · Write `compare_runs()` returning both score dictionaries and the ids whose `right` flipped.

# %%
def compare_runs():
    # BEGIN SOLUTION
    a, b = run_all(temperature=0.7, seed=1), run_all(temperature=0.7, seed=2)
    flipped = [i for i, x, y in zip(a.id, a.right, b.right) if x != y]
    return scores(a), scores(b), flipped
    # END SOLUTION


if SYSTEM:
    try:
        s1, s2, flipped = compare_runs()
        print("run A:", s1, "\nrun B:", s2, "\nflipped:", flipped)
        (D.workdir("D3_4") / "two_runs.json").write_text(json.dumps({"A": s1, "B": s2, "flipped": flipped,
                                                                     "provider": G.mode()}, indent=1), encoding="utf-8")
        D.check(len(flipped) <= len(QUESTIONS), "two runs compared question by question")
    except NotImplementedError:
        print("✏️ compare_runs() is not written yet")

# %% [markdown]
# ## ✱ Stretch · The question's language, and both halves of a section
#
# Each section is written twice, in English and in Arabic. If the halves disagree, the answer depends on the language
# of the question. Compare the numbers in the two halves of every section and list the sections where they differ.

# %%
def halves_disagree() -> list[tuple[str, set, set]]:
    # BEGIN SOLUTION
    out = []
    for sid, body in BOOK.items():
        en, ar = D.halves(body)
        en_n, ar_n = numbers(en.split("\n", 1)[-1]), numbers(ar.split("\n", 1)[-1])
        if en_n != ar_n:
            out.append((sid, en_n - ar_n, ar_n - en_n))
    return out
    # END SOLUTION


try:
    for sid, only_en, only_ar in halves_disagree():
        print(sid, "only in English:", only_en, "| only in Arabic:", only_ar)
except NotImplementedError:
    pass

# %% [markdown]
# 🔍 A digit check is crude: Arabic text often writes small numbers as words, so some sections differ only in how
# the number is written. Read each flagged pair. Where the halves really disagree, the fix belongs to the handbook's
# owner, not to the prompt: report it to the senior permits officer.

# %% [markdown]
# ## Checkpoint
#
# 1. An answer cites [PH-04] and states a fee that is only in PH-16. Which check catches it?
#    <details><summary>Answer</summary>The number check: every number in the answer must appear in a cited section.</details>
# 2. Why count false refusals separately from correct refusals?
#    <details><summary>Answer</summary>A model that refuses everything scores perfectly on refusals and fails every applicant.</details>
# 3. Run A and run B differ by two questions. What do you report?
#    <details><summary>Answer</summary>Both runs and the spread, not the better one.</details>
#
# **Carry forward.** `artifacts/D3_4/run1.jsonl` and `two_runs.json` are the evidence for LO6.

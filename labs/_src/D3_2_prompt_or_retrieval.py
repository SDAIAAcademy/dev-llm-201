# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx>=0.28", "pydantic>=2.11", "numpy>=2.0", "pandas>=2.2"]
# ///
# %% [markdown]
# # Lab 3.2 · Whole handbook or retrieved sections
#
# Day 3 · Session 2 (Long context or retrieval) · 30 min.
#
# The handbook is small: 18 sections. It fits in one prompt. Should Rafeef send all of it with every question, or
# only the sections a search finds? You measure the tokens, price both at the desk's volume, compare the answers on
# the 22 answerable questions, and write the choice down with its evidence.
#
# **Reference state.** `data/handbook/`, `data/questions.jsonl`, `data/price_sheet.json`, and the course's simple
# reference search `desk.keyword_top`. Nothing from Lab 3.1.
#
# **Tasks**
# - [ ] 1 · Tokens for the whole handbook in the prompt (5')
# - [ ] 2 · Cost per question at 2,000 questions a month (6')
# - [ ] 3 · Answers with the whole handbook (7')
# - [ ] 4 · Answers with two retrieved sections (7')
# - [ ] 5 · Choose for the desk and write why (5')
# - [ ] ✱ Stretch · Order the sections so the stable part of the prompt comes first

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
import pandas as pd
import desk as D
import gateway as G
print("mode:", G.mode(), "| quick:", D.QUICK)

BOOK = D.handbook()
QUESTIONS = [q for q in D.load_jsonl("questions.jsonl") if q["answerable"]][: D.pick(22, 10)]
PRICES = json.loads((D.DATA / "price_sheet.json").read_text(encoding="utf-8"))["models"]
SYSTEM = ("You are Rafeef. Answer only from the sources and cite the section id in brackets. Reply in the same "
          "language as the question.")
VOLUME = 2000  # questions a month, the desk's estimate


def ask(section_ids: list[str], question: str):
    return G.chat([{"role": "system", "content": SYSTEM},
                   {"role": "user", "content": D.sources_block(section_ids, BOOK) + f"\nQuestion: {question}"}],
                  temperature=0)


# %% [markdown]
# ## 1 · Tokens for the whole handbook in the prompt (5')
#
# Count tokens the way the provider bills them: from the `usage` of a real call, not by counting words.
#
# ✏️ **Exercise** · Send one question with all 18 sections and with the top two sections, and record the input
# tokens of each.

# %%
ALL = sorted(BOOK)


def measure_tokens(question: str) -> dict:
    # BEGIN SOLUTION
    whole = ask(ALL, question)
    top2 = ask(D.keyword_top(question, 2, BOOK), question)
    return {"whole": whole.input_tokens, "top2": top2.input_tokens}
    # END SOLUTION


try:
    TOKENS = measure_tokens(QUESTIONS[0]["question"])
except NotImplementedError:
    TOKENS = {"whole": ask(ALL, QUESTIONS[0]["question"]).input_tokens,
              "top2": ask(D.keyword_top(QUESTIONS[0]["question"], 2, BOOK), QUESTIONS[0]["question"]).input_tokens}
print(TOKENS, "| counted by:", G.mode())
D.check(TOKENS["whole"] > 3 * TOKENS["top2"], "the whole handbook costs several times the input of two sections")

# %% [markdown]
# 🔍 The stand-in estimates tokens from characters; a real tokenizer counts Arabic and English differently. With a
# key, compare the two counts.

# %% [markdown]
# ## 2 · Cost per question at 2,000 questions a month (6')
#
# The labs use the free route. In production the desk would pay; the price sheet holds the paid route's prices,
# read on the date it states.
#
# ✏️ **Exercise** · Write `monthly_cost(input_tokens, output_tokens, alias)` in US dollars for `VOLUME` questions, from
# `PRICES[alias]["input_usd_per_m"]` and `["output_usd_per_m"]`. Price both designs with 60 output tokens.

# %%
def monthly_cost(input_tokens: int, output_tokens: int, alias: str = "gemma-31b") -> float:
    # BEGIN SOLUTION
    p = PRICES[alias]
    per_question = (input_tokens * p["input_usd_per_m"] + output_tokens * p["output_usd_per_m"]) / 1_000_000
    return per_question * VOLUME
    # END SOLUTION


try:
    COST = {k: monthly_cost(v, 60) for k, v in TOKENS.items()}
    print({k: f"${v:,.2f} a month" for k, v in COST.items()})
    D.check(abs(monthly_cost(1_000_000 // VOLUME, 0) - PRICES["gemma-31b"]["input_usd_per_m"]) < 1e-9,
            "a million input tokens a month costs the input price")
except NotImplementedError:
    COST = None
    print("✏️ monthly_cost() is not written yet")

# %% [markdown]
# ## 3 · Answers with the whole handbook (7')
#
# A right answer states every fact in the question's `must_state`. Arabic answers are compared after folding.

# %%
def states_all(answer: str, facts: list[str]) -> bool:
    a = D.normalise_arabic(answer).replace(",", "")
    return all(D.normalise_arabic(f).replace(",", "") in a for f in facts)


# %% [markdown]
# ✏️ **Exercise** · Write `score(design)`: run every question through `design(question) -> answer` and return the
# share of right answers, with the list of rows (id, right, answer).

# %%
def score(design) -> tuple[float, list[dict]]:
    # BEGIN SOLUTION
    rows = []
    for q in QUESTIONS:
        answer = design(q["question"])
        rows.append({"id": q["id"], "right": states_all(answer, q["must_state"]), "answer": answer})
    return sum(r["right"] for r in rows) / len(rows), rows
    # END SOLUTION


def whole(question: str) -> str:
    return ask(ALL, question).text


def top2(question: str) -> str:
    return ask(D.keyword_top(question, 2, BOOK), question).text


try:
    WHOLE, whole_rows = score(whole)
    print(f"whole handbook: {WHOLE:.0%} right")
except NotImplementedError:
    WHOLE = None
    print("✏️ score() is not written yet")

# %% [markdown]
# ## 4 · Answers with two retrieved sections (7')

# %%
if WHOLE is not None:
    TOP2, top2_rows = score(top2)
    print(f"two retrieved sections: {TOP2:.0%} right")
    missed = [q["id"] for q in QUESTIONS if not set(q["sections"]) & set(D.keyword_top(q["question"], 2, BOOK))]
    print("questions whose section the search did not find:", missed)
    result = {"tokens": TOKENS, "cost_month_usd": COST, "right_whole": WHOLE, "right_top2": TOP2,
              "search_missed": missed, "provider": G.mode()}
    (D.workdir("D3_2") / "comparison.json").write_text(json.dumps(result, indent=1), encoding="utf-8")

# %% [markdown]
# 🔍 Read the rows that differ between the two designs. When the search misses the section, the answer cannot be
# right, however good the model. Lab 3.3 measures search on its own.

# %% [markdown]
# ## 5 · Choose for the desk and write why (5')
#
# ✏️ **Exercise** · Write `CHOICE`: `whole` or `retrieval`, and three sentences that cite your numbers: cost, right
# answers, and what happens when the handbook grows to 300 sections.

# %%
def choose():
    # BEGIN SOLUTION
    extra = COST["whole"] - COST["top2"]
    choice = "whole" if WHOLE > TOP2 and extra < 50 else "retrieval"
    return {"choice": choice, "status": "a recommendation; the head of the help desk decides, as the budget's owner",
            "why": [f"At {VOLUME:,} questions a month the whole handbook costs ${extra:,.2f} more a month on the paid route "
                    f"({TOKENS['whole']} against {TOKENS['top2']} input tokens a question).",
                    f"It answered {WHOLE:.0%} right against {TOP2:.0%} with two sections; the search missed {len(missed)} questions' sections.",
                    f"At 300 sections the prompt would grow to about {TOKENS['whole'] * 300 // len(ALL):,} input tokens a "
                    "question, slower and dearer on every call: revisit the choice then, with the better search of Lab 3.3."]}
    # END SOLUTION


try:
    CHOICE = choose()
    print(json.dumps(CHOICE, indent=1))
except NotImplementedError:
    print("✏️ choose() is not written yet")

# %% [markdown]
# ## ✱ Stretch · The stable part of the prompt first
#
# Some providers discount input that repeats exactly from the start of an earlier request (a prompt cache). Build the
# whole-handbook prompt so everything that never changes comes first, and measure how many characters two different
# questions share from the start.

# %%
def shared_prefix(question_a: str, question_b: str) -> int:
    # BEGIN SOLUTION
    def prompt(q):
        return SYSTEM + "\n" + D.sources_block(ALL, BOOK) + f"\nQuestion: {q}"
    a, b = prompt(question_a), prompt(question_b)
    return next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
    # END SOLUTION


try:
    n = shared_prefix(QUESTIONS[0]["question"], QUESTIONS[1]["question"])
    print(f"{n:,} characters in common from the start")
except NotImplementedError:
    pass

# %% [markdown]
# ## Checkpoint
#
# 1. The whole handbook fits the context window and costs little at today's volume. Why might you still retrieve later?
#    <details><summary>Answer</summary>Cost and latency grow with every question's input, and the handbook will grow.</details>
# 2. Retrieval answered fewer questions right than the whole handbook. What do you fix first?
#    <details><summary>Answer</summary>The search: an answer cannot be right when the right section was not retrieved.</details>
# 3. Where do the prices in your cost come from, and when do you read them again?
#    <details><summary>Answer</summary>The provider's price list on a stated date; read it again before any decision that uses them.</details>
#
# **Carry forward.** `artifacts/D3_2/comparison.json` holds the tokens, costs and both scores.

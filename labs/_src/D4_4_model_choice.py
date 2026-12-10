# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx>=0.28", "pydantic>=2.11", "numpy>=2.0", "pandas>=2.2"]
# ///
# %% [markdown]
# # Lab 4.4 · Choose among three models
#
# Day 4 · Session 4 (Open-weight versus hosted models and licences) · 35 min.
#
# Three candidate models, one gateway, one frozen evaluation set. You run the set on each model, report quality,
# latency and cost per request, read each model's licence and where the desk's data may be sent, and write the choice
# with its evidence: the paragraph the help desk's head will sign.
#
# **Reference state.** The course's frozen evaluation set `data/reference/eval_set.json` (30 handbook questions,
# 8 unanswerable), `data/price_sheet.json`, `gateway.toml`, and the classification register's reference answer
# `data/reference/register_key.json`. Nothing from Lab 4.3.
#
# **Quota.** 30 cases × 3 models = 90 requests, more than a free day allows: run quick mode (10 cases a model) on the
# free tier, or the full set with credits.
#
# **Tasks**
# - [ ] 1 · Run the evaluation set on three models (10')
# - [ ] 2 · Latency: median and slowest tenth (6')
# - [ ] 3 · Cost per request from the price sheet (6')
# - [ ] 4 · Licences: open weights or hosted only (5')
# - [ ] 5 · Write the choice with its evidence (8')
# - [ ] ✱ Stretch · Rerun the winner with another seed and see whether the choice holds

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
import statistics
import pandas as pd
import desk as D
import gateway as G
print("mode:", G.mode(), "| quick:", D.QUICK)

BOOK = D.handbook()
EVAL = D.reference("eval_set")
CASES = EVAL["cases"] if not D.QUICK else [c for c in EVAL["cases"] if c["expected"]["answerable"]][:7] + \
    [c for c in EVAL["cases"] if not c["expected"]["answerable"]][:3]
PRICES = json.loads((D.DATA / "price_sheet.json").read_text(encoding="utf-8"))
MODELS = ["gemma-31b", "gemma-26b-a4b", "nemotron-ultra"]
print(EVAL["version"], "frozen on", EVAL["frozen_on"], "|", len(CASES), "cases per model")

SYSTEM = ("You are Rafeef, the permits help desk assistant of Al-Qatad City Municipality. Answer only from the sources "
          "and cite the section id in brackets, like [PH-03]. When a section says it replaces another, use the newer "
          "section. If the sources do not answer the question, reply NO_ANSWER and say an officer can help. Reply in "
          "the same language as the question.")


def right(case: dict, text: str) -> bool:
    refused = text.strip().startswith("NO_ANSWER")
    if not case["expected"]["answerable"]:
        return refused
    a = D.normalise_arabic(text).replace(",", "")
    return not refused and all(D.normalise_arabic(f).replace(",", "") in a for f in case["expected"]["must_state"])


# %% [markdown]
# ## 1 · Run the evaluation set on three models (10')
#
# Same prompt, same sources, same settings; only the alias changes. Keep every reply: latency and cost come from
# the same calls.
#
# ✏️ **Exercise** · Write `run_model(alias, **settings)` returning one row per case: `case`, `right`, `latency_s`,
# `input_tokens`, `output_tokens`, `cost_usd` (from `G.price(alias, reply)`), and `served_by` (`reply.alias`: a
# fallback may have answered).

# %%
def run_model(alias: str, **settings) -> list[dict]:
    # BEGIN SOLUTION
    rows = []
    for c in CASES:
        ids = D.keyword_top(c["input"], 3, BOOK)
        r = G.chat([{"role": "system", "content": SYSTEM},
                    {"role": "user", "content": D.sources_block(ids, BOOK) + f"\nQuestion: {c['input']}"}],
                   alias=alias, **({"temperature": 0} | settings))
        rows.append({"case": c["case"], "right": right(c, r.text), "latency_s": r.latency_s,
                     "input_tokens": r.input_tokens, "output_tokens": r.output_tokens,
                     "cost_usd": G.price(alias, r), "served_by": r.alias})
    return rows
    # END SOLUTION


try:
    RUNS = {m: pd.DataFrame(run_model(m)) for m in MODELS}
    for m, df in RUNS.items():
        print(f"{m:>15}: {df.right.mean():.0%} right | served by {sorted(set(df.served_by))}")
    for m, df in RUNS.items():
        D.save_jsonl(D.workdir("D4_4") / f"run_{m}.jsonl", df.to_dict("records"))
except NotImplementedError:
    RUNS = None
    print("✏️ run_model() is not written yet")

# %% [markdown]
# 🔍 If a row was served by another alias, the gateway fell back: that row measures the fallback, not the model you
# asked for. Report it, or rerun those cases.

# %% [markdown]
# ## 2 · Latency: median and slowest tenth (6')
#
# The median says what a typical applicant waits. The slowest tenth says what the unlucky ones wait, and an average
# hides it.
#
# ✏️ **Exercise** · Write `latency_summary(seconds)` returning the median and the 90th percentile (nearest rank: the
# value below which nine tenths of the requests fall).

# %%
def latency_summary(seconds: list[float]) -> dict:
    # BEGIN SOLUTION
    s = sorted(seconds)
    rank = max(1, -(-9 * len(s) // 10))  # nearest rank: ceil(0.9 n)
    return {"median_s": round(statistics.median(s), 2), "p90_s": round(s[rank - 1], 2)}
    # END SOLUTION


try:
    D.check(latency_summary([1.0] * 9 + [5.0]) == {"median_s": 1.0, "p90_s": 1.0}
            and latency_summary([1.0] * 8 + [5.0, 6.0])["p90_s"] == 5.0, "nearest-rank 90th percentile")
    LAT = {m: latency_summary(df.latency_s.tolist()) for m, df in (RUNS or {}).items()}
    print(LAT, "|", G.mode())
except NotImplementedError:
    LAT = {}
    print("✏️ latency_summary() is not written yet")

# %% [markdown]
# 🔍 Free routes share capacity with everyone else; their latency on a given afternoon says little about a paid
# route or the entity's own hosting. The stand-in's latencies are scripted from the alias's profile.

# %% [markdown]
# ## 3 · Cost per request from the price sheet (6')
#
# The free route costs nothing and is rate-limited. The price sheet holds each model's paid price, read on a date:
# that is what production would cost.
#
# ✏️ **Exercise** · Check `G.price` by hand for one reply: input tokens × input price + output tokens × output
# price, per million. Then report the mean cost per request and the cost of 2,000 requests a month for each model.

# %%
def by_hand(alias: str, input_tokens: int, output_tokens: int) -> float:
    # BEGIN SOLUTION
    p = PRICES["models"][alias]
    return (input_tokens * p["input_usd_per_m"] + output_tokens * p["output_usd_per_m"]) / 1_000_000
    # END SOLUTION


try:
    if RUNS:
        row = RUNS["nemotron-ultra"].iloc[0]
        D.check(abs(by_hand("nemotron-ultra", row.input_tokens, row.output_tokens) - row.cost_usd) < 1e-12,
                "G.price agrees with the price sheet")
    COST = {m: {"per_request_usd": round(float(df.cost_usd.mean()), 6), "per_2000_usd": round(float(df.cost_usd.mean()) * 2000, 2)}
            for m, df in (RUNS or {}).items()}
    print(COST, "| prices read on", PRICES["read_on"])
except NotImplementedError:
    COST = {}
    print("✏️ by_hand() is not written yet")

# %% [markdown]
# ## 4 · Licences: open weights or hosted only (5')
#
# The classification register decides where each kind of data may go. Applicants' requests are Restricted: under the
# desk's own rule (the case's assumption of an approval by the municipality's data management office, since the
# national guideline itself limits generative AI tools to Public data) they may reach only a model the municipality
# hosts itself, which needs open weights under a licence
# that allows that use. Public handbook text may go to a hosted free route.
#
# ✏️ **Exercise** · From the price sheet's licence fields, write `where(alias)`: the endpoints each model may serve,
# `hosted-free` always and `entity-hosted` only with open weights. Then open each licence page and note one condition
# that matters for the desk.

# %%
REGISTER = D.reference("register_key")
print(json.dumps(REGISTER, ensure_ascii=False)[:300], "…")


def where(alias: str) -> list[str]:
    # BEGIN SOLUTION
    m = PRICES["models"][alias]
    return ["hosted-free"] + (["entity-hosted"] if m["open_weights"] else [])
    # END SOLUTION


try:
    LICENCES = {m: {"licence": PRICES["models"][m]["licence_tag"], "page": PRICES["models"][m]["licence_page"],
                    "may_serve": where(m)} for m in MODELS}
    print(pd.DataFrame(LICENCES).T.to_string())
except NotImplementedError:
    LICENCES = {}
    print("✏️ where() is not written yet")

# %% [markdown]
# 🔍 A licence tag is a pointer, not a reading. Before a real decision, read the licence and any use policy it refers
# to, and ask the entity's legal adviser; the course does not give legal advice.

# %% [markdown]
# ## 5 · Write the choice with its evidence (8')
#
# ✏️ **Exercise** · Write `CHOICE`: the model for Rafeef, and four sentences: quality (both kinds of question), latency
# (median and slowest tenth), cost at the desk's volume, and where the data may go. Name the provider that produced
# the numbers, so nobody mistakes a stand-in run for a model run.

# %%
def choose() -> dict:
    # BEGIN SOLUTION
    table = pd.DataFrame({m: {"right": RUNS[m].right.mean(), **LAT[m], **COST[m]} for m in MODELS}).T
    best = table.sort_values(["right", "per_request_usd"], ascending=[False, True]).index[0]
    t = table.loc[best]
    tied = [m for m in MODELS if m != best and table.loc[m, "right"] == t.right]
    rank = (f"tied with {', '.join(tied)}, so the cheaper one is chosen" if tied else "the best of the three")
    return {"model": best, "provider": G.mode(),
            "status": "recommendation by the AI engineer; the head of the help desk decides",
            "evidence": [
        f"Quality: {t.right:.0%} of the {len(CASES)} cases right on {EVAL['version']}, {rank}.",
        f"Latency: median {t.median_s} s, 90th percentile {t.p90_s} s.",
        f"Cost: ${t.per_2000_usd} for 2,000 requests at the paid price read on {PRICES['read_on']}.",
        f"Data: licence {LICENCES[best]['licence']}; may serve {', '.join(LICENCES[best]['may_serve'])}, so, under the "
        "desk's own approved rule, Restricted requests can stay on the municipality's own hosting."]}
    # END SOLUTION


try:
    CHOICE = choose()
    print(json.dumps(CHOICE, indent=1))
    (D.workdir("D4_4") / "choice.json").write_text(json.dumps(CHOICE, indent=1), encoding="utf-8")
    D.check(CHOICE["provider"] == G.mode(), "the choice names the provider behind its numbers")
except (NotImplementedError, KeyError, TypeError):
    print("✏️ choose() is not written yet, or an earlier step is missing")

# %% [markdown]
# ## ✱ Stretch · Does the choice hold on another run?
#
# Rerun the chosen model and the runner-up at temperature 0.7 with two seeds. If the gap between them is smaller than
# the gap between two runs of the same model, the choice rests on noise.

# %%
def rerun() -> dict:
    # BEGIN SOLUTION
    out = {}
    for m in MODELS[:2]:
        out[m] = [round(float(pd.DataFrame(run_model(m, temperature=0.7, seed=s)).right.mean()), 2) for s in (1, 2)]
    return out
    # END SOLUTION


try:
    if RUNS:
        print(rerun(), "|", G.mode())
except NotImplementedError:
    pass

# %% [markdown]
# ## Checkpoint
#
# 1. A fallback answered a third of one model's cases. What does that do to the comparison?
#    <details><summary>Answer</summary>Those rows measure the fallback; report it, or rerun them on the model you meant.</details>
# 2. Why report the 90th percentile as well as the median?
#    <details><summary>Answer</summary>The median hides the slow requests that some applicants will wait through.</details>
# 3. The cheapest model scores two points lower than the best. What else decides?
#    <details><summary>Answer</summary>Whether two points exceed the run-to-run spread, and where the data may be sent.</details>
#
# **Carry forward.** `artifacts/D4_4/choice.json` and the three run files: the method the capstone's model choice
# repeats on the bookings desk.

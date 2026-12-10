# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx>=0.28", "pydantic>=2.11", "numpy>=2.0", "pandas>=2.2"]
# ///
# %% [markdown]
# # Lab 1.2 · Settings that change the answer
#
# Day 1 · Session 2 (Sampling, reasoning effort and token limits) · 30 min.
#
# The same request can come back different, cut short or several times more expensive, depending on three or four
# numbers in the request body. You measure each one on a desk question, then write the settings Rafeef uses for four
# kinds of task.
#
# **Reference state.** `gateway.toml` and the handbook. Nothing from Lab 1.1.
#
# **Tasks**
# - [ ] 1 · Five samples at two temperatures (7')
# - [ ] 2 · A reply cut by the token limit (6')
# - [ ] 3 · Reasoning effort and what it costs (7')
# - [ ] 4 · A settings table for four kinds of task (6')
# - [ ] 5 · Tokens and cost per setting (4')
# - [ ] ✱ Stretch · Fix a seed and see what it does and does not promise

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

import pandas as pd
import desk as D
import gateway as G
print("mode:", G.mode(), "| quick:", D.QUICK)

SYSTEM = "You are Rafeef, the permits help desk assistant. Reply to the applicant in two sentences."
QUESTION = "My food truck permit runs out next month. What should I do?"
MESSAGES = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": QUESTION}]

# %% [markdown]
# ## 1 · Five samples at two temperatures (7')
#
# Temperature scales how far the sampler strays from the most likely next token. At 0 the reply should barely move;
# higher, it varies.
#
# ✏️ **Exercise** · Write `distinct_replies(temperature, n)`: send `MESSAGES` `n` times at that temperature (pass a
# different `seed` each time) and return the number of distinct reply texts.

# %%
N = D.pick(5, 3)


def distinct_replies(temperature: float, n: int) -> int:
    # BEGIN SOLUTION
    texts = {G.chat(MESSAGES, temperature=temperature, seed=i).text for i in range(n)}
    return len(texts)
    # END SOLUTION


# %%
try:
    spread = {t: distinct_replies(t, N) for t in (0.0, 1.0)}
except NotImplementedError:
    spread = {0.0: 1, 1.0: N}
print(f"distinct replies out of {N}:", spread)
D.observe(spread[0.0] <= spread[1.0], "temperature 0 varies no more than temperature 1")

# %% [markdown]
# 🔍 Temperature 0 narrows the choice; it does not promise identical bytes on every provider. Anything a program reads
# (a label, a field) is checked by code anyway.

# %% [markdown]
# ## 2 · A reply cut by the token limit (6')
#
# `max_tokens` caps the reply. A capped reply looks like a short normal one unless you read the stop signal.
#
# ✏️ **Exercise** · Write `is_cut(reply)` that returns True when the reply stopped because of the limit.

# %%
def is_cut(reply) -> bool:
    # BEGIN SOLUTION
    return reply.stop == "length"
    # END SOLUTION


short = G.chat(MESSAGES, temperature=0, max_tokens=12)
full = G.chat(MESSAGES, temperature=0)
print(repr(short.text), short.stop)
try:
    D.check(is_cut(short) and not is_cut(full), "the capped reply is detected, the full one is not")
except NotImplementedError:
    print("✏️ is_cut() is not written yet")

# %% [markdown]
# ## 3 · Reasoning effort and what it costs (7')
#
# Reasoning models spend hidden tokens before they answer. You pay for them as output tokens.
#
# ✏️ **Exercise** · Fill `effort_rows`: for each effort `low`, `medium`, `high`, one call with `reasoning_effort` set,
# and a row with the effort, output tokens, reasoning tokens and latency.

# %%
def effort_table() -> pd.DataFrame:
    rows = []
    for effort in ("low", "medium", "high"):
        # BEGIN SOLUTION
        r = G.chat(MESSAGES, temperature=0, reasoning_effort=effort)
        rows.append({"effort": effort, "output_tokens": r.output_tokens, "reasoning_tokens": r.reasoning_tokens,
                     "latency_s": round(r.latency_s, 2)})
        # END SOLUTION
    return pd.DataFrame(rows)


try:
    efforts = effort_table()
except NotImplementedError:
    efforts = pd.DataFrame([{"effort": "low", "output_tokens": 92, "reasoning_tokens": 64, "latency_s": 1.6}])
print(efforts.to_string(index=False))
D.observe(efforts.output_tokens.is_monotonic_increasing, "more effort, more output tokens")

# %% [markdown]
# 🔍 Not every model or route accepts `reasoning_effort`; some ignore it, some refuse the request. Read the provider's
# page for the model before you rely on it.

# %% [markdown]
# ## 4 · A settings table for four kinds of task (6')
#
# ✏️ **Exercise** · Fill `SETTINGS` for Rafeef's four kinds of task with a temperature, a `max_tokens` and an effort
# (`None` when no reasoning is needed), and a reason of a few words each.

# %%
def settings() -> dict:
    # BEGIN SOLUTION
    return {
        "extract fields": {"temperature": 0, "max_tokens": 200, "effort": None, "why": "a program reads it"},
        "classify intent": {"temperature": 0, "max_tokens": 10, "effort": None, "why": "one label, one answer"},
        "grounded answer": {"temperature": 0, "max_tokens": 300, "effort": "low", "why": "facts from sources, cited"},
        "draft a reply": {"temperature": 0.7, "max_tokens": 250, "effort": None, "why": "wording may vary, an officer edits"},
    }
    # END SOLUTION


try:
    SETTINGS = settings()
except NotImplementedError:
    SETTINGS = {k: {"temperature": 0, "max_tokens": 300, "effort": None, "why": "reference"} for k in
                ("extract fields", "classify intent", "grounded answer", "draft a reply")}
print(pd.DataFrame(SETTINGS).T.to_string())
D.check(SETTINGS["extract fields"]["temperature"] == 0 and SETTINGS["classify intent"]["temperature"] == 0,
        "whatever a program reads runs at temperature 0")

# %% [markdown]
# ## 5 · Tokens and cost per setting (4')
#
# `G.price(alias, reply)` prices one reply at the paid rate of its model, from `data/price_sheet.json` (read on
# 2026-11-24). The free route costs nothing but is rate-limited; the paid rate is what the desk pays at volume.

# %%
rows = []
for label, params in [("plain", {}), ("effort high", {"reasoning_effort": "high"}), ("capped at 60", {"max_tokens": 60})]:
    r = G.chat(MESSAGES, temperature=0, **params)
    rows.append({"setting": label, "in": r.input_tokens, "out": r.output_tokens,
                 "usd per 1,000 requests": round(1000 * G.price("gemma-31b", r), 4)})
cost = pd.DataFrame(rows)
print(cost.to_string(index=False), "\nprovider:", G.mode())
D.observe(cost.loc[1, "out"] > cost.loc[0, "out"], "high effort costs more output tokens")

# %% [markdown]
# ## ✱ Stretch · A seed
#
# Send the same request at temperature 1 twice with `seed=7`, then twice with `seed=8`. A seed makes repeated runs
# more alike where the provider supports it; it is not a promise across providers or model versions.

# %%
def seeded(seed: int) -> int:
    # BEGIN SOLUTION
    return len({G.chat(MESSAGES, temperature=1.0, seed=seed).text for _ in range(2)})
    # END SOLUTION


try:
    print("distinct with seed 7:", seeded(7), "| with seed 8:", seeded(8))
except NotImplementedError:
    pass

# %% [markdown]
# ## Checkpoint
#
# 1. A reply ends mid-sentence and `stop` is `length`. What do you change first?
#    <details><summary>Answer</summary>Raise max_tokens or shorten what you ask for; never pass a cut reply to a program.</details>
# 2. Why does high reasoning effort cost more even when the visible answer is the same length?
#    <details><summary>Answer</summary>The hidden reasoning tokens are billed as output tokens.</details>
# 3. Which of Rafeef's tasks may run above temperature 0, and why?
#    <details><summary>Answer</summary>Drafting a reply that an officer edits: wording may vary, nothing parses it.</details>
#
# **Carry forward.** The `SETTINGS` table is the default for Labs 2.2, 3.4 and 4.4.

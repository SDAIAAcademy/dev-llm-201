# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx>=0.28", "pydantic>=2.11", "numpy>=2.0", "pandas>=2.2"]
# ///
# %% [markdown]
# # Lab 1.1 · One gateway, three models
#
# Day 1 · Session 1 (Three API shapes and gateways) · 35 min.
#
# Before any data reaches a model you decide which model may receive it. Then you make one call by hand, read three
# raw request and response pairs field by field, and put three models behind one gateway so that swapping a model is
# an edit to one file, not to the code.
#
# **Reference state.** The case files in `data/`, three raw pairs in `data/raw_pairs/`, and `gateway.toml`. Nothing
# from another lab.
#
# **AI policy.** Step 2, the first raw call, is written **without AI help**. In the other steps an assistant may
# explain, not write.
#
# **Tasks**
# - [ ] 1 · Classify six files and record the endpoint each may reach (6')
# - [ ] 2 · The first raw call by hand, AI off (7')
# - [ ] 3 · Annotate three raw pairs field by field (8')
# - [ ] 4 · Three aliases in the gateway file, one calling function (7')
# - [ ] 5 · Swap the model by editing the file only (7')
# - [ ] ✱ Stretch · Give the default alias a fallback order for a busy free model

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
import desk as D
import gateway as G
print("mode:", G.mode(), "| quick:", D.QUICK)

# %% [markdown]
# ## 1 · Classify six files and record the endpoint each may reach (6')
#
# The municipality classifies data at four levels (Data Classification Policy): Top Secret, Secret, Restricted,
# Public. SDAIA's generative AI guidelines for government (section 3.5) say employees must not enter data classified
# Restricted or higher into generative AI tools, and limit their use to Public data.
#
# **Al-Qatad's own rule** (the case organisation's, not a national text) turns that into three endpoints:
#
# | Endpoint | What it is | May receive |
# |---|---|---|
# | `hosted-free` | a shared free route on a hosted provider | Public only |
# | `entity-hosted` | an open-weight model the municipality runs on its own servers | Public, and Restricted under the municipality's own approval |
# | `none` | no model at all | anything a model never needs |
#
# ⚠️ The guideline's text makes no exception for a model an entity runs itself: it limits generative AI tools to
# Public data. Al-Qatad's `entity-hosted` route for Restricted data is **an assumption of the case**: that the
# municipality's data management office approved its own hosted model for Restricted data after a risk assessment.
# A real entity confirms that with its own data management office before any Restricted data reaches a model.
#
# The files here are synthetic training copies, so in this course every file may go to the free route. The register
# records what **the production file** would be.
#
# ✏️ **Exercise** · Fill `REGISTER` with `[level, endpoint]` for each of the six files. Look inside each one first:
# `requests.jsonl` holds what citizens write; the `applicants` table holds phone numbers and email addresses.

# %%
for name in ["requests.jsonl", "pilot_traces.jsonl"]:
    print(name, "→", D.load_jsonl(name)[0])
con = D.connect(D.DATA / "cases.sqlite")
print("applicants →", dict(con.execute("SELECT * FROM applicants LIMIT 1").fetchone()))
print("cases →", dict(con.execute("SELECT * FROM cases LIMIT 1").fetchone()))

# %%
def build_register() -> dict:
    # BEGIN SOLUTION
    return {
        "handbook/": ["Public", "hosted-free"],
        "requests.jsonl": ["Restricted", "entity-hosted"],
        "cases.sqlite: applicants": ["Restricted", "none"],
        "cases.sqlite: cases": ["Restricted", "entity-hosted"],
        "price_sheet.json": ["Public", "hosted-free"],
        "pilot_traces.jsonl": ["Restricted", "entity-hosted"],
    }
    # END SOLUTION


# %%
# Check, with a safety net: the cells below still run when the exercise is not done yet
try:
    REGISTER = build_register()
except NotImplementedError:
    REGISTER = D.reference("register_key")
key = D.reference("register_key")
wrong = [f for f in key if REGISTER.get(f) != key[f]]
print("differs from the reference:", wrong or "nothing")
D.check(not wrong, "register matches the reference")
(D.workdir("D1_1") / "register.json").write_text(json.dumps(REGISTER, indent=1), encoding="utf-8")

# %% [markdown]
# 🔍 The `applicants` table goes to **no** model: Rafeef never needs a phone number to answer. Keeping a field away
# from every model is cheaper than any filter.

# %% [markdown]
# ## 2 · The first raw call by hand, AI off (7')
#
# A model call is one HTTPS request. `G.http_client()` gives you an `httpx.Client` with the provider's address and
# key (or the stand-in, when no key is set).
#
# ✏️ **Exercise** · Write `raw_call(client, model, question)`: POST to `/chat/completions` a JSON body with `model`,
# a system message ("You are Rafeef, the permits help desk assistant."), the user's question and `temperature` 0.
# Raise on an HTTP error and return the parsed JSON.

# %%
MODEL = G.config()["aliases"]["gemma-31b"]["model"]


def raw_call(client, model: str, question: str) -> dict:
    # BEGIN SOLUTION
    body = {"model": model, "temperature": 0,
            "messages": [{"role": "system", "content": "You are Rafeef, the permits help desk assistant."},
                         {"role": "user", "content": question}]}
    r = client.post("/chat/completions", json=body)
    r.raise_for_status()
    return r.json()
    # END SOLUTION


# %%
try:
    with G.http_client() as client:
        data = raw_call(client, MODEL, "How long is a food truck permit valid?")
except NotImplementedError:
    data = json.loads((D.DATA / "raw_pairs" / "A_chat_message.json").read_text(encoding="utf-8"))["response"]
print(json.dumps(data, indent=1, ensure_ascii=False)[:900])
D.check("choices" in data and "usage" in data, "a chat-message response with choices and usage")

# %% [markdown]
# ## 3 · Annotate three raw pairs field by field (8')
#
# The three files in `data/raw_pairs/` were written for the course in the documented shape of each API (they were not
# captured from a live service): **A** chat-message (Chat Completions), **B** item-list (Responses), **C** the
# provider-neutral Open Responses specification.
#
# ✏️ **Exercise** · For each pair, write the path to five fields in the **response**: the reply's text, the stop
# signal, input tokens, output tokens and the name of the tool called. Write `None` where the response has no such
# field. Paths look like `choices[0].message.content`.

# %%
PAIRS = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((D.DATA / "raw_pairs").glob("*.json"))}
for name, pair in PAIRS.items():
    print(f"--- {name}: {pair['shape']}\n", json.dumps(pair["response"], indent=1)[:700])


def get_path(obj, path: str | None):
    """Follow a path like 'output[1].content[0].text' into a JSON object."""
    if path is None:
        return None
    for part in path.replace("]", "").split("."):
        name, *idx = part.split("[")
        obj = obj[name] if name else obj
        for i in idx:
            obj = obj[int(i)]
    return obj


# %%
def annotate() -> dict:
    # BEGIN SOLUTION
    return {
        "A_chat_message": {"text": "choices[0].message.content", "stop": "choices[0].finish_reason",
                           "input_tokens": "usage.prompt_tokens", "output_tokens": "usage.completion_tokens",
                           "tool_call": "choices[0].message.tool_calls[0].function.name"},
        "B_item_list": {"text": "output[1].content[0].text", "stop": "status",
                        "input_tokens": "usage.input_tokens", "output_tokens": "usage.output_tokens", "tool_call": None},
        "C_open_responses": {"text": None, "stop": "status", "input_tokens": "usage.input_tokens",
                             "output_tokens": "usage.output_tokens", "tool_call": "output[0].name"},
    }
    # END SOLUTION


# %%
try:
    ANNOTATION = annotate()
except NotImplementedError:
    ANNOTATION = D.reference("raw_pairs_key")
key = D.reference("raw_pairs_key")
score = 0
for name, fields in key.items():
    for field, ref in fields.items():
        mine = ANNOTATION[name].get(field)
        ok = get_path(PAIRS[name]["response"], mine) == get_path(PAIRS[name]["response"], ref)
        score += ok
        if not ok:
            print(f"{name}.{field}: yours {mine!r}, reference {ref!r}")
print(f"{score} of 15 fields right")
D.check(score == 15, "all fifteen fields annotated")

# %% [markdown]
# 🔍 In A the tool call's arguments are a **JSON string** inside JSON: parse them. In B the reasoning item comes
# before the message, so `output[0]` is not the text. In C the item `examplegw:route_info` carries a vendor prefix:
# Open Responses lets a provider add its own item types that way, and a client skips what it does not know.

# %% [markdown]
# ## 4 · Three aliases in the gateway file, one calling function (7')
#
# Application code should name an **alias** ("the desk's default model"), never a provider or a model id.
#
# ✏️ **Exercise** · Write `ask(question, alias=None)` that calls `G.chat` with the system message of step 2 and
# returns the `Reply`. It must not contain a model id or a provider name.

# %%
CFG = D.workdir("D1_1") / "gateway.toml"
CFG.write_text((D.LABS / "gateway.toml").read_text(encoding="utf-8"), encoding="utf-8")
G.use_config(CFG)  # this lab works on its own copy of the alias file
print({a: v["model"] for a, v in G.config()["aliases"].items()})


def ask(question: str, alias: str | None = None):
    # BEGIN SOLUTION
    return G.chat([{"role": "system", "content": "You are Rafeef, the permits help desk assistant."},
                   {"role": "user", "content": question}], alias=alias, temperature=0)
    # END SOLUTION


# %%
import inspect

try:
    replies = {a: ask("How long is a food truck permit valid?", a) for a in G.config()["aliases"]}
    source = inspect.getsource(ask)
except NotImplementedError:
    replies, source = {}, ""
for a, r in replies.items():
    print(f"{a:16} {r.provider:9} {r.model:40} {r.output_tokens:4} tokens  {r.latency_s:.2f} s")
D.check(not replies or not any(m in source for m in ("google/", "nvidia/", "openrouter")),
        "ask() names no model and no provider")

# %% [markdown]
# ## 5 · Swap the model by editing the file only (7')
#
# ✏️ **Exercise** · Change the `default` of your copy of the alias file to `nemotron-ultra` by editing the text of
# the file (no code change), then call `ask` without an alias.

# %%
def set_default(path: Path, alias: str) -> None:
    # BEGIN SOLUTION
    text = path.read_text(encoding="utf-8")
    current = G.config(path)["default"]
    path.write_text(text.replace(f'default = "{current}"', f'default = "{alias}"'), encoding="utf-8")
    # END SOLUTION


before = ask("How long is a food truck permit valid?") if replies else None
try:
    set_default(CFG, "nemotron-ultra")
except NotImplementedError:
    print("✏️ set_default() is not written yet")
after = ask("How long is a food truck permit valid?") if replies else None
if before and after:
    print("before:", before.alias, before.model, "\nafter: ", after.alias, after.model)
    D.check(before.model != after.model and G.config()["default"] == "nemotron-ultra", "the model changed, the code did not")

# %% [markdown]
# ## ✱ Stretch · A fallback order
#
# Free models are shared and answer 429 when busy. `fallbacks = ["gemma-26b-a4b"]` under an alias tells the gateway
# what to try next. Add one to `nemotron-ultra` in your copy and read `G.chat` to see where it is used.

# %%
def add_fallback(path: Path) -> None:
    # BEGIN SOLUTION
    text = path.read_text(encoding="utf-8").replace('model = "nvidia/nemotron-3-ultra-550b-a55b:free"',
                                                    'model = "nvidia/nemotron-3-ultra-550b-a55b:free"\nfallbacks = ["gemma-31b"]')
    path.write_text(text, encoding="utf-8")
    # END SOLUTION


try:
    add_fallback(CFG)
    print(G.config()["aliases"]["nemotron-ultra"])
except NotImplementedError:
    pass
G.use_config(D.LABS / "gateway.toml")

# %% [markdown]
# ## Checkpoint
#
# 1. Which file goes to no model at all, and why is that the cheapest control?
#    <details><summary>Answer</summary>The applicants table: an answer about a permit never needs a phone number, so it never leaves the database.</details>
# 2. In which shape is the reply's text not the first output item, and what comes first?
#    <details><summary>Answer</summary>The item-list shape (B): a reasoning item comes before the message item.</details>
# 3. You swapped the default model. Which file changed, and which did not?
#    <details><summary>Answer</summary>Only the alias file changed; the application code (ask) did not.</details>
#
# **Carry forward.** `artifacts/D1_1/register.json` is the classification register every later lab respects.

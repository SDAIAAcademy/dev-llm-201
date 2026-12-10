# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx>=0.28", "pydantic>=2.11", "numpy>=2.0", "pandas>=2.2"]
# ///
# %% [markdown]
# # Lab 2.3 · Typed tools and tool errors
#
# Day 2 · Session 3 (Tool definitions, typed arguments and tool errors) · 35 min.
#
# A tool is a function the model may ask you to run. The model sees only its name, its description and the JSON
# Schema of its arguments, so those are the tool's whole interface. You write Rafeef's case-status tool with typed
# arguments, make its errors say what to send instead, watch the model recover from a bad call, and stop a tool
# that hangs.
#
# **Reference state.** A fresh copy of `data/cases.sqlite` in `artifacts/D2_3/`. Nothing from another lab.
#
# **Tasks**
# - [ ] 1 · Read the schema generated from a typed function (5')
# - [ ] 2 · Typed arguments for the case-status tool (7')
# - [ ] 3 · Errors that say what to send instead (8')
# - [ ] 4 · One round trip: a bad call, an error, a good call (8')
# - [ ] 5 · A tool that times out (7')
# - [ ] ✱ Stretch · Describe the same tool in the item-list shape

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
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout

from pydantic import BaseModel, Field, ValidationError
import desk as D
import gateway as G
import permits as P
print("mode:", G.mode(), "| quick:", D.QUICK)

con = D.connect(D.fresh_db("D2_3"))

# %% [markdown]
# ## 1 · Read the schema generated from a typed function (5')
#
# `permits.tool_schema(fn)` turns a function's type hints and docstring into the definition the model receives.
# Here it is for a function from another desk: the Markets and Kiosks Desk's stall lookup.

# %%
def stall_lookup(stall_no: int, market: str = "Central") -> dict:
    """Look up a market stall by its number: holder, rent band and renewal month."""
    ...


print(json.dumps(P.tool_schema(stall_lookup), indent=1))

# %% [markdown]
# ✏️ **Exercise** · From the printed definition, fill in `READ`: which arguments the model must send, which it may
# leave out, and where the model learns what the tool is for.

# %%
def read_schema():
    # BEGIN SOLUTION
    return {"required": ["stall_no"], "optional": ["market"], "purpose_from": "description"}
    # END SOLUTION


try:
    READ = read_schema()
    spec = P.tool_schema(stall_lookup)["function"]
    D.check(READ["required"] == spec["parameters"]["required"] and READ["purpose_from"] == "description",
            "you read the definition the model reads")
except NotImplementedError:
    print("✏️ read_schema() is not written yet")

# %% [markdown]
# ## 2 · Typed arguments for the case-status tool (7')
#
# ✏️ **Exercise** · Write `StatusArgs`, a pydantic model with one field, `case_id`: a string matching
# `^QP-2027-\d{4}$`, with a description that shows an example. The model is what rejects `qp-2027-42` before the
# database sees it.

# %%
def make_args():
    # BEGIN SOLUTION
    class StatusArgs(BaseModel):
        case_id: str = Field(pattern=r"^QP-2027-\d{4}$", description="The case number, like QP-2027-0042")
    return StatusArgs
    # END SOLUTION


try:
    StatusArgs = make_args()
except NotImplementedError:
    StatusArgs = P.GetCaseArgs
for value in ["QP-2027-0042", "qp-2027-42", "QP-2027-00042"]:
    try:
        StatusArgs(case_id=value)
        print(value, "→ accepted")
    except ValidationError as e:
        print(value, "→ rejected:", e.errors()[0]["msg"])
D.check(StatusArgs.model_json_schema()["properties"]["case_id"].get("description"), "the argument has a description")

# %% [markdown]
# ## 3 · Errors that say what to send instead (8')
#
# A model that receives `"error"` alone retries blindly or gives up. One that receives *what was wrong and what to
# send* fixes the call.
#
# ✏️ **Exercise** · Write `case_status(case_id)`: validate with `StatusArgs`; on a validation error raise
# `P.ToolError` with a message that names the right format and gives an example; when no case matches, raise one
# that tells the model to ask the applicant to check the number. Return status, permit type, district and missing
# documents only: no contact details.

# %%
def case_status(case_id: str) -> dict:
    """Look up one permit case by its case number (QP-2027-NNNN): status, permit type, district, missing documents."""
    # BEGIN SOLUTION
    try:
        args = StatusArgs(case_id=case_id)
    except ValidationError:
        raise P.ToolError(f"wrong format: {case_id!r}. Send the case number as QP-2027 and four digits, like QP-2027-0042")
    row = con.execute("SELECT case_id, status, permit_type, district, missing_docs FROM cases WHERE case_id = ?",
                      (args.case_id,)).fetchone()
    if row is None:
        raise P.ToolError(f"no case {args.case_id}: ask the applicant to check the number")
    return dict(row)
    # END SOLUTION


TOOLS = [P.tool_schema(case_status)]
IMPLS = {"case_status": case_status}
try:
    print(case_status("QP-2027-0042"))
    for bad in ["qp-2027-42", "QP-2027-9999"]:
        print(bad, "→", P.call_tool(IMPLS, "case_status", {"case_id": bad}))
    errs = [P.call_tool(IMPLS, "case_status", {"case_id": b})["error"] for b in ["qp-2027-42", "QP-2027-9999"]]
    D.check("QP-2027-0042" in errs[0] and "check the number" in errs[1], "each error says what to do next")
    D.check("phone" not in case_status("QP-2027-0042"), "no contact details leave the tool")
except NotImplementedError:
    IMPLS = {"case_status": lambda case_id: P.CaseDB(D.fresh_db("D2_3")).get_case(case_id)}
    print("✏️ case_status() is not written yet: the reference tool stands in")

# %% [markdown]
# ## 4 · One round trip: a bad call, an error, a good call (8')
#
# ✏️ **Exercise** · Write `round_trip(question)`: send the question with `tools=TOOLS`; while the reply asks for
# tools, append the assistant message, run each call with `P.call_tool`, append a `tool` message with the result as
# JSON and the call's `id`, and call again. Stop after four model calls. Return the messages.

# %%
SYSTEM = "You are Rafeef, the permits help desk assistant. Use the case_status tool to answer status questions."


def round_trip(question: str, max_calls: int = 4) -> list[dict]:
    msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": question}]
    # BEGIN SOLUTION
    for _ in range(max_calls):
        r = G.chat(msgs, tools=TOOLS, temperature=0)
        msgs.append(r.message)
        if not r.tool_calls:
            break
        for call in r.tool_calls:
            result = P.call_tool(IMPLS, call["name"], call["arguments"])
            msgs.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result, ensure_ascii=False)})
    return msgs
    # END SOLUTION


try:
    convo = round_trip("What's the status of my case qp-2027-42?")
    for m in convo[1:]:
        calls = [c["function"]["arguments"] for c in (m.get("tool_calls") or [])]
        print(f"{m['role']:>9}:", calls or m.get("content"))
    tool_msgs = [json.loads(m["content"]) for m in convo if m["role"] == "tool"]
    D.observe(len(tool_msgs) >= 2 and "error" in tool_msgs[0] and "error" not in tool_msgs[-1],
            "the model read the error and sent a good call")
except NotImplementedError:
    print("✏️ round_trip() is not written yet")

# %% [markdown]
# 🔍 The error message did the work: it carried the format and an example. Change it to `"invalid"` and run the cell
# again: what does the model do now? With the stand-in, it gives up; with a real model, try it and see.

# %% [markdown]
# ## 5 · A tool that times out (7')
#
# The case system sometimes takes 30 seconds to answer. Rafeef cannot keep an applicant waiting that long.
#
# ✏️ **Exercise** · Write `with_timeout(fn, seconds)`: a wrapper that runs `fn` in a worker thread and, if it has not
# finished in `seconds`, raises `P.ToolError` saying the case system did not answer and that an officer will follow
# up. The model then has something true to tell the applicant.

# %%
def slow_case_status(case_id: str) -> dict:
    time.sleep(D.pick(3.0, 1.5))
    return {"case_id": case_id, "status": "under_review"}


POOL = ThreadPoolExecutor(max_workers=2)


def with_timeout(fn, seconds: float):
    # BEGIN SOLUTION
    def wrapped(**kwargs):
        future = POOL.submit(fn, **kwargs)
        try:
            return future.result(timeout=seconds)
        except FutureTimeout:
            raise P.ToolError(f"the case system did not answer in {seconds:g} s: tell the applicant an officer will follow up")
    return wrapped
    # END SOLUTION


try:
    guarded = {"case_status": with_timeout(slow_case_status, 0.5)}
    t0 = time.perf_counter()
    out = P.call_tool(guarded, "case_status", {"case_id": "QP-2027-0042"})
    waited = time.perf_counter() - t0
    print(out, f"after {waited:.1f} s")
    D.check("error" in out and waited < 1.0, "the applicant waits half a second, not the tool's full delay")
except NotImplementedError:
    print("✏️ with_timeout() is not written yet")

# %% [markdown]
# ## ✱ Stretch · The same tool in the item-list shape
#
# In the item-list (Responses) shape a function tool is flat: `{"type": "function", "name", "description",
# "parameters"}`. Convert `TOOLS[0]`.

# %%
def to_item_list(tool: dict) -> dict:
    # BEGIN SOLUTION
    f = tool["function"]
    return {"type": "function", "name": f["name"], "description": f["description"], "parameters": f["parameters"]}
    # END SOLUTION


try:
    flat = to_item_list(TOOLS[0])
    print(json.dumps(flat)[:200], "…")
    D.check("function" not in flat and flat["name"] == "case_status", "flat definition, same schema")
except NotImplementedError:
    pass
POOL.shutdown(wait=False, cancel_futures=True)

# %% [markdown]
# ## Checkpoint
#
# 1. What does the model know about a tool before it calls it?
#    <details><summary>Answer</summary>Its name, its description and the JSON Schema of its arguments: nothing else.</details>
# 2. Why validate arguments in the tool when the schema already gives the pattern?
#    <details><summary>Answer</summary>Models do not always follow the schema, and the tool is the last place to stop a bad value.</details>
# 3. What should a timed-out tool return to the model?
#    <details><summary>Answer</summary>An error that says what happened and what to tell the applicant, not a silent wait.</details>

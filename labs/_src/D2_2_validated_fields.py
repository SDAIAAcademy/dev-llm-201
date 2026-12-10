# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx>=0.28", "pydantic>=2.11", "numpy>=2.0", "pandas>=2.2"]
# ///
# %% [markdown]
# # Lab 2.2 · Extract validated fields from 50 requests
#
# Day 2 · Session 2 (Constrained decoding versus validate and retry) · 35 min.
#
# The desk's systems need fields, not prose: what the applicant wants, which case, which permit, which date. You
# write the schema, ask for it two ways (a JSON Schema response format, and plain instructions followed by
# validation), retry at most twice, send what still fails to the officers' queue, and score 50 labelled requests.
#
# **Reference state.** `data/requests.jsonl`: 50 synthetic citizen requests in English and Arabic, each with its
# correct fields. Nothing from another lab.
#
# **Quota.** 50 requests, plus retries, is about the free tier's daily limit. Quick mode (`DESK_QUICK=1`) runs 20.
#
# **Tasks**
# - [ ] 1 · The schema with its constraints (6')
# - [ ] 2 · Constrained mode: ask with a JSON Schema (6')
# - [ ] 3 · Validate and retry, at most twice (9')
# - [ ] 4 · A fallback to the officers' queue (5')
# - [ ] 5 · Schema-valid rate and field accuracy on 50 (9')
# - [ ] ✱ Stretch · Compare the two modes on the same 50 requests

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
from datetime import date
from typing import Literal

import pandas as pd
from pydantic import BaseModel, Field, ValidationError, model_validator
import desk as D
import gateway as G
print("mode:", G.mode(), "| quick:", D.QUICK)

REQUESTS = D.load_jsonl("requests.jsonl")[: D.pick(50, 20)]
print(len(REQUESTS), "requests;", REQUESTS[1]["text"])

# %% [markdown]
# ## 1 · The schema with its constraints (6')
#
# ✏️ **Exercise** · Define `PermitRequest` with six fields, every one present (use `None` when the text does not say):
# `intent` (one of `status`, `documents`, `fee`, `book_inspection`, `cancel`, `complaint`), `case_id` (`QP-2027-`
# and four digits), `permit_type` (`FT`, `FL`, `TN`, `EV`), `inspection_date` (a date), `district` (one of the eight),
# `language` (`en` or `ar`). Every constraint you write is one the model can no longer break silently.

# %%
DISTRICTS = Literal["North", "South", "East", "West", "Central", "Old Market", "Harbour", "Industrial"]


def make_schema():
    # BEGIN SOLUTION
    class PermitRequest(BaseModel):
        intent: Literal["status", "documents", "fee", "book_inspection", "cancel", "complaint"]
        case_id: str | None = Field(pattern=r"^QP-2027-\d{4}$", description="As written by the applicant; null if absent")
        permit_type: Literal["FT", "FL", "TN", "EV"] | None
        inspection_date: date | None
        district: DISTRICTS | None
        language: Literal["en", "ar"]
    return PermitRequest
    # END SOLUTION


try:
    PermitRequest = make_schema()
except NotImplementedError:
    class PermitRequest(BaseModel):  # the reference schema, so the rest of the lab runs
        intent: Literal["status", "documents", "fee", "book_inspection", "cancel", "complaint"]
        case_id: str | None = Field(pattern=r"^QP-2027-\d{4}$")
        permit_type: Literal["FT", "FL", "TN", "EV"] | None
        inspection_date: date | None
        district: DISTRICTS | None
        language: Literal["en", "ar"]
SCHEMA = PermitRequest.model_json_schema()
print(json.dumps(SCHEMA)[:400], "…")
D.check(set(SCHEMA["required"]) == {"intent", "case_id", "permit_type", "inspection_date", "district", "language"},
        "all six fields required, nullable where the text may be silent")

# %% [markdown]
# A schema checks the **shape**. One rule needs the text: a case number in the answer must appear in the request
# (after Arabic-Indic digits are folded). Otherwise the model invented it.

# %%
class CheckedRequest(PermitRequest):
    source: str = Field(exclude=True)

    @model_validator(mode="after")
    def case_id_is_in_the_text(self):
        if self.case_id and self.case_id not in D.normalise_arabic(self.source).upper():
            raise ValueError(f"case_id {self.case_id} does not appear in the request: use null")
        return self


def validate(raw: str, source: str) -> PermitRequest:
    start, end = raw.find("{"), raw.rfind("}")
    data = json.loads(raw[start:end + 1]) if start >= 0 else json.loads(raw)
    return CheckedRequest(**data, source=source)


SYSTEM = ("You extract permit requests for Al-Qatad's help desk. Reply with one JSON object only, with the fields "
          "intent, case_id, permit_type, inspection_date, district and language. Use null for anything the text does not say.")

# %% [markdown]
# ## 2 · Constrained mode: ask with a JSON Schema (6')
#
# ✏️ **Exercise** · Write `ask_constrained(text)`: one call at temperature 0 with
# `response_format={"type": "json_schema", "json_schema": {"name": "PermitRequest", "schema": SCHEMA}}`. Return the
# reply's text. Not every route enforces the schema, so you still validate.

# %%
def ask_constrained(text: str) -> str:
    # BEGIN SOLUTION
    fmt = {"type": "json_schema", "json_schema": {"name": "PermitRequest", "schema": SCHEMA}}
    return G.chat([{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}],
                  temperature=0, response_format=fmt).text
    # END SOLUTION


def ask_plain(text: str, history: list[dict] | None = None) -> str:
    msgs = history or [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}]
    return G.chat(msgs, temperature=0).text


try:
    raw = ask_constrained(REQUESTS[0]["text"])
    print(raw)
except NotImplementedError:
    print("✏️ ask_constrained() is not written yet")

# %% [markdown]
# ## 3 · Validate and retry, at most twice (9')
#
# ✏️ **Exercise** · Write `extract(text, retries=2)`: ask in plain mode, validate; on a parse or validation error,
# send the model its own reply and the error ("That JSON is invalid: … Reply with the corrected JSON only.") and try
# again, at most `retries` times. Return `(obj, attempts)`, or `(None, attempts)` when every attempt failed.

# %%
def extract(text: str, retries: int = 2, ask=ask_plain):
    # BEGIN SOLUTION
    history = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}]
    raw = ask(text, history)
    for attempt in range(retries + 1):
        try:
            return validate(raw, text), attempt + 1
        except (ValidationError, ValueError) as e:
            if attempt == retries:
                return None, attempt + 1
            history += [{"role": "assistant", "content": raw},
                        {"role": "user", "content": f"That JSON is invalid: {str(e)[:400]}\nReply with the corrected JSON only."}]
            raw = ask(text, history)
    # END SOLUTION


try:
    obj, attempts = extract(REQUESTS[0]["text"])
    print(attempts, "attempt(s) →", obj)
    always_bad = lambda text, history: "Sorry, I cannot help with that."
    bad, n = extract("anything", ask=always_bad)
    D.check(bad is None and n == 3, "the retry stops after two retries")
except NotImplementedError:
    extract = None
    print("✏️ extract() is not written yet")

# %% [markdown]
# ## 4 · A fallback to the officers' queue (5')
#
# A request that still fails after its retries is not dropped and not guessed: it goes to a person.
#
# ✏️ **Exercise** · Write `route(request)`: run `extract`; on success return `("auto", obj, attempts)`; on failure
# append `{"id", "text", "reason"}` to `QUEUE` and return `("officer", None, attempts)`.

# %%
QUEUE: list[dict] = []


def route(request: dict):
    # BEGIN SOLUTION
    obj, attempts = extract(request["text"])
    if obj is not None:
        return "auto", obj, attempts
    QUEUE.append({"id": request["id"], "text": request["text"], "reason": f"no valid object after {attempts} attempts"})
    return "officer", None, attempts
    # END SOLUTION


# %% [markdown]
# ## 5 · Schema-valid rate and field accuracy on 50 (9')

# %%
FIELDS = ["intent", "case_id", "permit_type", "inspection_date", "district", "language"]
rows = []
if extract is not None:
    for r in REQUESTS:
        try:
            how, obj, attempts = route(r)
        except NotImplementedError:
            obj, attempts = extract(r["text"])
            how = "auto" if obj else "officer"
        first_raw = ask_plain(r["text"])
        try:
            validate(first_raw, r["text"])
            first_ok = True
        except (ValidationError, ValueError):
            first_ok = False
        got = obj.model_dump(mode="json") if obj else {}
        rows.append({"id": r["id"], "valid_first": first_ok, "valid_final": obj is not None, "attempts": attempts,
                     **{f: got.get(f) == r["gold"][f] for f in FIELDS}})
    res = pd.DataFrame(rows)
    print(f"schema-valid on the first attempt: {res.valid_first.mean():.0%}; after retries: {res.valid_final.mean():.0%}; "
          f"to officers: {len(QUEUE)}")
    print("field accuracy:", res[FIELDS].mean().round(2).to_dict())
    print("all six fields right:", f"{res[FIELDS].all(axis=1).mean():.0%}", "| provider:", G.mode())
    D.save_jsonl(D.workdir("D2_2") / "results.jsonl", rows)
    D.observe(res.valid_final.mean() >= res.valid_first.mean(), "retries never lower the valid rate")

# %% [markdown]
# 🔍 Read the rows where a field is wrong, in `results.jsonl`. Look for two kinds: a number written in Arabic-Indic
# digits that the model did not fold, and a number the model **invented** for a request that has none. The
# validator catches the second; your counts depend on the model you ran.

# %% [markdown]
# ## ✱ Stretch · Constrained mode on the same requests
#
# Run `ask_constrained` on the same requests and score it the same way. Constrained decoding fixes the shape; does
# it fix the values?

# %%
def constrained_scores():
    # BEGIN SOLUTION
    out = []
    for r in REQUESTS:
        try:
            got = validate(ask_constrained(r["text"]), r["text"]).model_dump(mode="json")
        except (ValidationError, ValueError):
            got = {}
        out.append({f: got.get(f) == r["gold"][f] for f in FIELDS} | {"valid": bool(got)})
    return pd.DataFrame(out).mean().round(2).to_dict()
    # END SOLUTION


try:
    print("constrained mode:", constrained_scores())
except NotImplementedError:
    pass

# %% [markdown]
# ## Checkpoint
#
# 1. Constrained decoding returned valid JSON for every request. Why do you still validate?
#    <details><summary>Answer</summary>Some routes ignore the schema, and valid JSON can still hold a wrong or invented value.</details>
# 2. Why stop after two retries?
#    <details><summary>Answer</summary>Each retry costs a request and time; a request that fails three times needs a person.</details>
# 3. A request has no case number and the model returns QP-2027-0001. Which check catches it?
#    <details><summary>Answer</summary>The validator that requires the case number to appear in the request's text.</details>
#
# **Carry forward.** `artifacts/D2_2/results.jsonl` holds the schema-valid rate and field accuracy (LO3 evidence).

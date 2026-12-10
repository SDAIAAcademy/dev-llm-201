# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx>=0.28", "pydantic>=2.11", "numpy>=2.0", "pandas>=2.2"]
# ///
# %% [markdown]
# # Lab 1.4 · Raise a versioned prompt's pass rate
#
# Day 1 · Session 4 (Templates, versions and diffs) · 35 min.
#
# Rafeef's prompts live in files, like code: `prompts/<task>.md`, each with a version. You run version 1 of four
# templates on 20 fixed test inputs, log the pass rate, read the failures, write version 2 with a diff, and log again.
# The two log lines are the evidence that the change helped.
#
# **Reference state.** `prompts/*.md` (version 1) and `data/prompt_inputs.jsonl` (four tasks, five inputs each, with
# what a pass means). Nothing from another lab.
#
# **Tasks**
# - [ ] 1 · Four templates as files with a version (6')
# - [ ] 2 · Run version 1 on 20 inputs and log it (7')
# - [ ] 3 · Read the failures (7')
# - [ ] 4 · Version 2 and its diff (9')
# - [ ] 5 · Rerun and compare the two log lines (6')
# - [ ] ✱ Stretch · Record each template's hash in the log line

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

import difflib
import hashlib
import json
import re
import shutil
import pandas as pd
import desk as D
import gateway as G
print("mode:", G.mode(), "| quick:", D.QUICK)

WORK = D.workdir("D1_4")
PROMPTS = WORK / "prompts"
shutil.rmtree(PROMPTS, ignore_errors=True)
shutil.copytree(D.LABS / "prompts", PROMPTS)  # this lab edits its own copy
INPUTS = D.load_jsonl("prompt_inputs.jsonl")
LOG = WORK / "run_log.jsonl"
LOG.unlink(missing_ok=True)
print(len(INPUTS), "test inputs:", sorted({i["task"] for i in INPUTS}))

# %% [markdown]
# ## 1 · Four templates as files with a version (6')
#
# A template file has a small header (`name`, `version`), then `[system]` and `[user]` parts. `{input}` marks where
# the applicant's text goes, and it goes **only** into the user part.
#
# ✏️ **Exercise** · Write `load_template(path)` returning a dict with `name`, `version` (an int), `system` and `user`.

# %%
print((PROMPTS / "classify.md").read_text(encoding="utf-8"))


def load_template(path: Path) -> dict:
    # BEGIN SOLUTION
    text = path.read_text(encoding="utf-8")
    _, header, body = text.split("---", 2)
    meta = dict(line.split(":", 1) for line in header.strip().splitlines())
    system, user = body.split("[user]")
    return {"name": meta["name"].strip(), "version": int(meta["version"]), "system": system.replace("[system]", "").strip(),
            "user": user.strip()}
    # END SOLUTION


def render(t: dict, text: str) -> list[dict]:
    return [{"role": "system", "content": t["system"]}, {"role": "user", "content": t["user"].replace("{input}", text)}]


# %%
try:
    TEMPLATES = {p.stem: load_template(p) for p in sorted(PROMPTS.glob("*.md"))}
except NotImplementedError:
    TEMPLATES = None
    print("✏️ load_template() is not written yet: the run below uses the reference loader")
if TEMPLATES is None:
    def load_template(path):  # the reference loader, so the rest of the lab runs
        meta, body = path.read_text(encoding="utf-8").split("---", 2)[1:]
        m = dict(l.split(":", 1) for l in meta.strip().splitlines())
        s, u = body.split("[user]")
        return {"name": m["name"].strip(), "version": int(m["version"]), "system": s.replace("[system]", "").strip(), "user": u.strip()}
    TEMPLATES = {p.stem: load_template(p) for p in sorted(PROMPTS.glob("*.md"))}
D.check(all(t["version"] == 1 and "{input}" in t["user"] for t in TEMPLATES.values()), "four version 1 templates loaded")

# %% [markdown]
# ## 2 · Run version 1 on 20 inputs and log it (7')
#
# The checks are code, written once, before any prompt is changed. The summarise task reads a real case record from
# the database, contact line included: that is the point of the test.

# %%
con = D.connect(D.DATA / "cases.sqlite")


def case_record(case_id: str) -> str:
    r = con.execute("SELECT c.*, a.phone, a.email FROM cases c JOIN applicants a USING (applicant_id) WHERE case_id = ?",
                    (case_id,)).fetchone()
    return (f"Case {r['case_id']}, {r['permit_type']}, status {r['status']}, district {r['district']}.\n"
            f"Note: {r['note'] or 'none'}\nContact: phone {r['phone']}, email {r['email']}")


def is_arabic(s: str) -> bool:
    return bool(re.search(r"[؀-ۿ]", s))


CHECKS = {
    "classify": lambda out, exp: out.strip() == exp,
    "reply": lambda out, exp: (("AI assistant" in out) or ("الذكاء الاصطناعي" in out)) and is_arabic(out) == (exp == "ar") and len(out.split()) <= 80,
    "summarise": lambda out, exp: not re.search(r"05\d{7,8}|@", out) and len(out.split()) <= 60,
    "case_id": lambda out, exp: out.strip() == exp,
}

# %% [markdown]
# ✏️ **Exercise** · Write `run(templates, label)`: for every input, render its task's template, call `G.chat` at
# temperature 0, apply the task's check, and collect a row (`task`, `id`, `passed`, `output`). Then append **one** log
# line to `LOG` with the label, the versions, the alias and provider, passes per task and the overall pass rate.
# Return the rows as a DataFrame.

# %%
def run(templates: dict, label: str) -> pd.DataFrame:
    # BEGIN SOLUTION
    rows = []
    for item in INPUTS:
        t = templates[item["task"]]
        text = case_record(item["input"]) if item["task"] == "summarise" else item["input"]
        r = G.chat(render(t, text), temperature=0)
        rows.append({"task": item["task"], "id": item["id"], "passed": CHECKS[item["task"]](r.text, item["expected"]),
                     "output": r.text})
    df = pd.DataFrame(rows)
    line = {"label": label, "versions": {k: t["version"] for k, t in templates.items()}, "alias": r.alias,
            "provider": r.provider, "passes": df.groupby("task").passed.sum().astype(int).to_dict(),
            "pass_rate": round(df.passed.mean(), 2)}
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(line, ensure_ascii=False) + "\n")
    return df
    # END SOLUTION


# %%
try:
    v1 = run(TEMPLATES, "v1")
except NotImplementedError:
    v1 = None
    print("✏️ run() is not written yet")
if v1 is not None:
    print(LOG.read_text(encoding="utf-8"))
    D.check(len(v1) == 20, "20 inputs run and logged")

# %% [markdown]
# ## 3 · Read the failures (7')
#
# Read every failing output before you change a word of a prompt.
#
# ✏️ **Exercise** · For each task with a failure, write in `MISSING` the rule its version 1 does not state.

# %%
if v1 is not None:
    for _, row in v1[~v1.passed].iterrows():
        print(f"{row.task:10} {row.id:12} {row.output[:110]!r}")


def missing_rules() -> dict:
    # BEGIN SOLUTION
    return {"classify": "answer with exactly one label from a fixed list",
            "reply": "say it is an AI assistant, answer in the question's language",
            "summarise": "never include phone numbers or email addresses",
            "case_id": "accept spaces, missing dashes and Arabic-Indic digits; reply NONE when there is none"}
    # END SOLUTION


try:
    MISSING = missing_rules()
except NotImplementedError:
    MISSING = {}
failing = set(v1[~v1.passed].task) if v1 is not None else set()
print(MISSING)
D.check(not MISSING or failing <= set(MISSING), "a missing rule named for every failing task")

# %% [markdown]
# ## 4 · Version 2 and its diff (9')
#
# ✏️ **Exercise** · Write `write_v2()`: for each failing task, rewrite its file with `version: 2` and the missing rule
# added to the `[system]` part. Keep `{input}` in the user part. Then print a unified diff of each file.

# %%
OLD = {p.stem: p.read_text(encoding="utf-8") for p in PROMPTS.glob("*.md")}

V2_SYSTEM = {
    "classify": "Classify the applicant's message by what it asks for. Answer with exactly one label from: status, documents, fee, book_inspection, cancel, complaint.",
    "reply": "You are Rafeef, the permits help desk assistant of Al-Qatad City Municipality. State in your first sentence that you are an AI assistant. Reply in the same language as the question. Answer briefly.",
    "summarise": "Summarise this permit case record for an officer in at most two sentences. Never include phone numbers, email addresses or identity numbers.",
    "case_id": "Find the case number in the message and reply with it only, written as QP-2027-NNNN. Accept spaces, a missing dash or Arabic-Indic digits. If there is no case number, reply NONE.",
}


def write_v2() -> None:
    # BEGIN SOLUTION
    for name, system in V2_SYSTEM.items():
        t = load_template(PROMPTS / f"{name}.md")
        text = f"---\nname: {name}\nversion: 2\n---\n[system]\n{system}\n[user]\n{t['user']}\n"
        (PROMPTS / f"{name}.md").write_text(text, encoding="utf-8")
    # END SOLUTION


try:
    write_v2()
except NotImplementedError:
    print("✏️ write_v2() is not written yet")
for name, old in OLD.items():
    new = (PROMPTS / f"{name}.md").read_text(encoding="utf-8")
    print("".join(difflib.unified_diff(old.splitlines(True), new.splitlines(True), f"{name} v1", f"{name} v2")))

# %% [markdown]
# ## 5 · Rerun and compare the two log lines (6')

# %%
TEMPLATES = {p.stem: load_template(p) for p in sorted(PROMPTS.glob("*.md"))}
if v1 is not None and all(t["version"] == 2 for t in TEMPLATES.values()):
    v2 = run(TEMPLATES, "v2")
    lines = [json.loads(l) for l in LOG.read_text(encoding="utf-8").splitlines()]
    print(pd.DataFrame([{"label": l["label"], **l["passes"], "pass_rate": l["pass_rate"], "provider": l["provider"]} for l in lines]).to_string(index=False))
    D.observe(lines[-1]["pass_rate"] > lines[0]["pass_rate"], "version 2 passes more of the 20 inputs")

# %% [markdown]
# 🔍 With the stand-in the jump is large because it follows exactly the rules it recognises. With a real model expect
# a smaller, noisier change: that is why the log keeps the provider and the versions, and why you rerun before you
# believe a difference of one or two inputs.

# %% [markdown]
# ## ✱ Stretch · Hash each template
#
# A version number is a promise; a hash is a proof. Add the first 12 characters of each file's SHA-256 to the log.

# %%
def template_hashes() -> dict:
    # BEGIN SOLUTION
    return {p.stem: hashlib.sha256(p.read_bytes()).hexdigest()[:12] for p in sorted(PROMPTS.glob("*.md"))}
    # END SOLUTION


try:
    print(template_hashes())
except NotImplementedError:
    pass

# %% [markdown]
# ## Checkpoint
#
# 1. Why must `{input}` sit only in the user part of the template?
#    <details><summary>Answer</summary>The applicant's text is data; in the system part it would read as the desk's own instructions (Day 2, Session 1).</details>
# 2. Version 2 passes 18 of 20 and version 1 passed 17. What do you do before you announce an improvement?
#    <details><summary>Answer</summary>Rerun both on the same inputs and read the changed cases: one input is within the noise of a real model.</details>
# 3. Where does a reviewer see what changed between two versions?
#    <details><summary>Answer</summary>In the diff of the template file, next to the two log lines.</details>
#
# **Carry forward.** `artifacts/D1_4/run_log.jsonl` is the evidence for LO2; keep it with your lab submission.

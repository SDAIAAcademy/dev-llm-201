# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx>=0.28", "pydantic>=2.11", "numpy>=2.0", "pandas>=2.2"]
# ///
# %% [markdown]
# # Setup check
#
# Run this once before Day 1. It imports what the labs need, reads the case files, and makes one call through the
# gateway: to the free hosted model when your key is set, to the scripted stand-in when it is not.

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

import importlib.util
missing = [m for m in ("httpx", "pydantic", "numpy", "pandas") if importlib.util.find_spec(m) is None]
print("missing packages:", missing or "none")

import desk as D
import gateway as G
print("python", sys.version.split()[0], "| mode:", G.mode())
print(len(D.handbook()), "handbook sections,", len(D.load_jsonl("requests.jsonl")), "requests,",
      len(D.load_jsonl("questions.jsonl")), "questions")
r = G.chat([{"role": "user", "content": "Say hello in one short sentence."}], temperature=0)
print(f"{r.provider} answered with {r.model}: {r.text[:80]!r}")
if r.provider == "standin":
    print("This is the scripted stand-in, not a language model. Put OPENROUTER_API_KEY in labs/.env to use a free hosted model.")
D.check(not missing and r.text, "ready for Day 1")

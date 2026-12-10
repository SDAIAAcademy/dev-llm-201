"""Shared helpers for the DEV-LLM-201 labs: the case study's files, quick mode, checks.

    import desk as D
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
from pathlib import Path

LABS = Path(__file__).resolve().parent
DATA = LABS / "data"
ARTIFACTS = LABS / "artifacts"
QUICK = os.environ.get("DESK_QUICK", "0") == "1"


def pick(full, quick):
    """The full value normally, the small one in quick mode (DESK_QUICK=1)."""
    return quick if QUICK else full


def check(ok: bool, what: str) -> None:
    """Print a tick or a cross; stop the notebook when a check fails."""
    print(("✅ " if ok else "❌ ") + what)
    assert ok, what


def observe(ok: bool, what: str) -> None:
    """Report what a model did, without stopping: a real model may behave otherwise, and that is a finding."""
    print(("✅ " if ok else "⚠️ not this time: ") + what)


def load_jsonl(name: str | Path) -> list[dict]:
    path = name if isinstance(name, Path) else DATA / name
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def save_jsonl(path: Path, rows: list[dict]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")
    return path


def handbook(folder: Path | None = None) -> dict[str, str]:
    """Section id -> the section's Markdown (English first, then Arabic)."""
    folder = folder or DATA / "handbook"
    return {p.stem: p.read_text(encoding="utf-8") for p in sorted(folder.glob("*.md"))}


def halves(section: str) -> tuple[str, str]:
    """The English and the Arabic half of a handbook section."""
    en, _, ar = section.partition("\n## ")
    return en.strip(), ("## " + ar).strip()


def reference(name: str):
    """A reference result for a safety net, written by the data generator or the trainer."""
    return json.loads((DATA / "reference" / f"{name}.json").read_text(encoding="utf-8"))


def workdir(lab: str) -> Path:
    d = ARTIFACTS / lab
    d.mkdir(parents=True, exist_ok=True)
    return d


def fresh_db(lab: str) -> Path:
    """A fresh copy of the case database for one lab, so write tools never change the shared file."""
    dst = workdir(lab) / "cases.sqlite"
    shutil.copyfile(DATA / "cases.sqlite", dst)
    return dst


def connect(path: Path) -> sqlite3.Connection:
    con = sqlite3.connect(path)
    con.row_factory = sqlite3.Row
    return con


ARABIC_INDIC = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def normalise_arabic(text: str) -> str:
    """Fold the spellings that differ in Arabic search: hamza forms, taa marbuta, alif maqsura,
    diacritics and tatweel; Arabic-Indic digits become Western digits."""
    t = text.translate(ARABIC_INDIC)
    t = re.sub(r"[ً-ْـ]", "", t)
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ة", "ه"), ("ى", "ي")):
        t = t.replace(a, b)
    return t.lower()


STOP = set("the and for can how what does with from that this are you your have will after before when which into about "
           "much many long need get there them than then also not per".split())


def terms(text: str) -> set[str]:
    """Normalised words of three letters or more, without common English stop words."""
    return {w for w in re.findall(r"\w{3,}", normalise_arabic(text)) if w not in STOP}


def keyword_top(question: str, k: int = 2, book: dict[str, str] | None = None) -> list[str]:
    """The course's reference retrieval: the k sections that share the most words with the question.
    Simple on purpose; Lab 3.3 builds better search."""
    book = book or handbook()
    q = terms(question)
    scored = sorted(book, key=lambda sid: (-len(q & terms(book[sid])), sid))
    return scored[:k]


def sources_block(section_ids: list[str], book: dict[str, str] | None = None) -> str:
    """Handbook sections wrapped as <source id="..."> blocks for a grounded prompt."""
    book = book or handbook()
    return "\n".join(f'<source id="{s}">{book[s]}</source>' for s in section_ids)

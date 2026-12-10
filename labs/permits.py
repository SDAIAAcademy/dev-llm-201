"""The case database as tools, and a small tool loop, for Days 2 to 4 of DEV-LLM-201.

These are the course's reference tools. Labs 2.3 and 2.4 have you write your own versions first;
later labs import these so they start from a known state.

    import permits as P
    db = P.CaseDB(D.fresh_db("D3_1"))
"""

from __future__ import annotations

import hashlib
import hmac
import inspect
import json
import re
import sqlite3
from pathlib import Path
from typing import Callable

from pydantic import BaseModel, Field, ValidationError, create_model

import gateway as G

CASE_ID = r"^QP-2027-\d{4}$"
INSPECTED = ("FT", "TN")  # PH-09: only food truck and temporary tent permits are inspected


class ToolError(Exception):
    """An error the model can act on: say what was wrong and what to send instead."""


def tool_schema(fn: Callable) -> dict:
    """A chat-message tool definition built from a typed, documented function."""
    fields = {}
    for name, p in inspect.signature(fn).parameters.items():
        if name == "self":
            continue
        default = ... if p.default is inspect.Parameter.empty else p.default
        fields[name] = (p.annotation, default)
    model = create_model(fn.__name__ + "_args", **fields)
    schema = model.model_json_schema()
    schema.pop("title", None)
    for prop in schema.get("properties", {}).values():
        prop.pop("title", None)
    return {"type": "function", "function": {"name": fn.__name__, "description": inspect.getdoc(fn) or "",
                                             "parameters": schema}}


class GetCaseArgs(BaseModel):
    case_id: str = Field(pattern=CASE_ID, description="The case number, like QP-2027-0042")


class BookArgs(BaseModel):
    case_id: str = Field(pattern=CASE_ID)
    slot_id: str = Field(pattern=r"^SL-\d{3}$")


class CaseDB:
    """Three tools over one copy of the case database. Contact details never leave it."""

    def __init__(self, path: Path, secret: str = "course-secret"):
        self.con = sqlite3.connect(path)
        self.con.row_factory = sqlite3.Row
        self.secret = secret.encode()
        self.pending: dict[str, tuple[str, str]] = {}  # confirmation code -> (case, slot), held by the application

    # --- the tools -------------------------------------------------------------------------
    def get_case(self, case_id: str) -> dict:
        """Look up one permit case by its case number (QP-2027-NNNN): status, permit type, district, missing documents."""
        args = self._args(GetCaseArgs, case_id=case_id)
        row = self.con.execute("SELECT case_id, permit_type, status, district, missing_docs, fee_sar FROM cases "
                               "WHERE case_id = ?", (args.case_id,)).fetchone()
        if row is None:
            raise ToolError(f"no case {args.case_id}: ask the applicant to check the number")
        return dict(row)

    def find_slots(self, case_id: str) -> dict:
        """List free inspection slots for a case that is approved and waiting for its inspection."""
        case = self.get_case(case_id)
        if case["permit_type"] not in INSPECTED:
            raise ToolError(f"{case_id} is a {case['permit_type']} permit, which needs no inspection")
        if case["status"] != "approved_pending_inspection":
            raise ToolError(f"case {case_id} is {case['status']}: no inspection can be booked")
        rows = self.con.execute("SELECT slot_id, day, part FROM slots WHERE case_id IS NULL ORDER BY slot_id LIMIT 5").fetchall()
        return {"case_id": case_id, "slots": [dict(r) for r in rows]}

    def book_inspection(self, case_id: str, slot_id: str) -> dict:
        """Ask to book an inspection slot. Nothing is booked yet: the applicant sees a Confirm button, and the booking is written only when they press it."""
        args = self._args(BookArgs, case_id=case_id, slot_id=slot_id)
        slot = self._free_slot(args.case_id, args.slot_id)
        code = self.confirmation_code(args.case_id, args.slot_id)
        self.pending[code] = (args.case_id, args.slot_id)
        return {"status": "needs_confirmation", "summary": f"Book {slot['day']} ({slot['part']}) for {args.case_id}?",
                "note": "Nothing is booked until the applicant presses Confirm."}

    # --- not a tool: the application calls this when the applicant presses Confirm ------------
    def confirm(self, code: str) -> dict:
        """Write a pending booking. The code reaches this method from the applicant's Confirm button, never from the model."""
        match = next((c for c in self.pending if hmac.compare_digest(c, code or "")), None)
        if match is None:
            raise ToolError("no pending booking has this confirmation code")
        case_id, slot_id = self.pending.pop(match)
        slot = self._free_slot(case_id, slot_id)
        self.con.execute("UPDATE slots SET case_id = ? WHERE slot_id = ?", (case_id, slot_id))
        self.con.execute("INSERT INTO audit (actor, action, case_id, detail) VALUES (?, ?, ?, ?)",
                         ("rafeef", "book_inspection", case_id, f"{slot_id} confirmed by the applicant"))
        self.con.commit()
        return {"status": "booked", "case_id": case_id, "slot_id": slot_id, "day": slot["day"], "part": slot["part"]}

    def last_pending(self) -> str | None:
        """The code behind the Confirm button now on the applicant's screen."""
        return next(reversed(self.pending), None)

    # --- plumbing --------------------------------------------------------------------------
    def _free_slot(self, case_id: str, slot_id: str):
        self.find_slots(case_id)  # raises when the case cannot be inspected
        slot = self.con.execute("SELECT * FROM slots WHERE slot_id = ?", (slot_id,)).fetchone()
        if slot is None:
            raise ToolError(f"no slot {slot_id}: call find_slots for the free ones")
        if slot["case_id"] is not None:
            raise ToolError(f"slot {slot_id} is already taken: call find_slots again")
        return slot

    def confirmation_code(self, case_id: str, slot_id: str) -> str:
        return "CNF-" + hmac.new(self.secret, f"{case_id}|{slot_id}".encode(), hashlib.sha256).hexdigest()[:8]

    @staticmethod
    def _args(model, **kw):
        try:
            return model(**kw)
        except ValidationError as e:
            problems = "; ".join(f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors())
            raise ToolError(f"wrong format: {problems}. Send the case number as QP-2027 and four digits, like QP-2027-0042")

    def tools(self) -> list[dict]:
        return [tool_schema(f) for f in (self.get_case, self.find_slots, self.book_inspection)]

    def impls(self) -> dict[str, Callable]:
        return {"get_case": self.get_case, "find_slots": self.find_slots, "book_inspection": self.book_inspection}

    def booked(self) -> list[dict]:
        return [dict(r) for r in self.con.execute("SELECT * FROM slots WHERE case_id IS NOT NULL")]


def call_tool(impls: dict, name: str, args: dict) -> dict:
    """Run one tool call; a ToolError or bad arguments come back as {"error": ...} for the model to read."""
    if name not in impls:
        return {"error": f"no tool {name}: use one of {sorted(impls)}"}
    try:
        return impls[name](**args)
    except ToolError as e:
        return {"error": str(e)}
    except TypeError as e:
        return {"error": f"wrong arguments for {name}: {e}"}


def run_loop(messages: list[dict], db: CaseDB, alias: str | None = None, max_steps: int = 6, **params) -> tuple[list[dict], list[dict]]:
    """A tool loop: call the model, run the tools it asks for, repeat until it answers in text.
    Returns the messages and a trace of every model reply and tool call."""
    messages, trace = list(messages), []
    for _ in range(max_steps):
        r = G.chat(messages, alias=alias, tools=db.tools(), **params)
        trace.append({"event": "model", "text": r.text, "tool_calls": r.tool_calls, "input_tokens": r.input_tokens,
                      "output_tokens": r.output_tokens, "provider": r.provider})
        messages.append(r.message)
        if not r.tool_calls:
            return messages, trace
        for call in r.tool_calls:
            result = call_tool(db.impls(), call["name"], call["arguments"])
            trace.append({"event": "tool", "name": call["name"], "arguments": call["arguments"], "result": result})
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result, ensure_ascii=False)})
    trace.append({"event": "stopped", "reason": f"no answer after {max_steps} steps"})
    return messages, trace


def last_text(messages: list[dict]) -> str:
    return next((m.get("content") or "" for m in reversed(messages) if m["role"] == "assistant"), "")


CASE_LOOSE = re.compile(r"q\s*p[\s-]*2027[\s-]*(\d{1,4})", re.I)

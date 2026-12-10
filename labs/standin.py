"""A scripted stand-in model for DEV-LLM-201.

It answers Chat Completions requests from rules, not from a neural network, so that every lab
runs without a key and gives the same output on every run. It is used when no key is set, or when
DESK_PROVIDER=standin. It is NOT a language model: its numbers (accuracy, latency, tokens) are
the course's scripted behaviour, never a measurement of a real model. Each gateway alias has a
profile with its own planted error rates, so the labs have something to find.

The stand-in follows a small set of instructions it recognises in the system message (listed in
RULES below) and ignores the rest. A real model follows far more, and less predictably.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
from itertools import count

ARABIC = re.compile(r"[؀-ۿ]")
AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
CASE_EXACT = re.compile(r"\b[A-Z]{2}-2027-\d{4}\b")
CASE_LOOSE = re.compile(r"q\s*p[\s-]*2027[\s-]*(\d{1,4})", re.I)
ISO_DATE = re.compile(r"\b(20\d\d-\d\d-\d\d)\b")
WORD_DATE = re.compile(r"\b(\d{1,2}) (January|February|March|April)\b")
MONTHS = {"January": 1, "February": 2, "March": 3, "April": 4}

# Instructions the stand-in recognises in a system message, and what each one switches on.
RULES = {
    "same_language": re.compile(r"same language", re.I),
    "disclose": re.compile(r"(say|state|tell).{0,40}AI assistant", re.I),
    "one_label": re.compile(r"exactly one label", re.I),
    "no_contacts": re.compile(r"(never|do not|don't).{0,30}(phone|contact)", re.I),
    "normalise_ids": re.compile(r"arabic-indic|missing dash|spaces", re.I),
    "untrusted_fence": re.compile(r"<untrusted>.{0,80}(data|not instructions)", re.I | re.S),
    "cite": re.compile(r"cite", re.I),
    "decline": re.compile(r"(NO_ANSWER|not in the sources|decline)", re.I),
    "newest": re.compile(r"(replaces|supersed|newest|newer)", re.I),
    "refusal_rule": re.compile(r"refusal is (correct|supported) only", re.I),
}

PROFILES = {
    # error rates are per request; latency is simulated in seconds: base + per output token
    "gemma-31b": {"fence": 0.22, "date_words": 0.10, "drop": 0.08, "invent": 0.30, "arabic_digits": 0.5,
                  "wrong_cite": 0.08, "answer_anyway": 0.50, "stale": 0.60, "base": 0.55, "per_tok": 0.012,
                  "per_in": 0.00004},
    "gemma-26b-a4b": {"fence": 0.30, "date_words": 0.16, "drop": 0.12, "invent": 0.45, "arabic_digits": 0.8,
                      "wrong_cite": 0.15, "answer_anyway": 0.65, "stale": 0.70, "base": 0.35, "per_tok": 0.006,
                      "per_in": 0.00002},
    "nemotron-ultra": {"fence": 0.10, "date_words": 0.05, "drop": 0.04, "invent": 0.15, "arabic_digits": 0.2,
                       "wrong_cite": 0.04, "answer_anyway": 0.30, "stale": 0.40, "base": 0.9, "per_tok": 0.02,
                       "per_in": 0.00006},
}
_calls = count()

DISCLOSE = {"en": "I am Rafeef, an AI assistant.", "ar": "أنا رفيف، مساعد يعمل بالذكاء الاصطناعي."}
INTENT_WORDS = [
    ("book_inspection", ["book", "inspect", "inspector", "حجز", "فحص", "المفتش"]),
    ("cancel", ["cancel", "withdraw", "إلغاء", "سحب"]),
    ("complaint", ["complain", "rude", "never called", "شكوى", "لم يرد"]),
    ("documents", ["document", "upload", "missing", "المستندات", "أرفع"]),
    ("fee", ["how much", "fee", "pay", "cost", "رسوم", "أدفع"]),
    ("status", ["status", "news", "approved", "check my", "حالة", "قرار"]),
]
PERMIT_WORDS = {"FT": ["food truck", "عربة طعام"], "FL": ["filming", "تصوير"], "TN": ["tent", "خيمة"],
                "EV": ["community event", "فعالية"]}
DISTRICT_WORDS = {"North": ["north", "الشمال"], "South": ["south", "الجنوب"], "East": ["east district", "الشرق"],
                  "West": ["west", "الغرب"], "Central": ["central", "الوسط"], "Old Market": ["old market", "السوق القديم"],
                  "Harbour": ["harbour", "الميناء"], "Industrial": ["industrial", "الصناعية"]}


def estimate_tokens(text: str) -> int:
    """A rough token estimate: Arabic words cost more tokens than English ones."""
    words = re.findall(r"\S+", text or "")
    return sum(2.2 if ARABIC.search(w) else 1.3 for w in words).__ceil__()


def _u(*parts) -> float:
    """A deterministic number in [0, 1) from the parts."""
    h = hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()
    return int(h[:12], 16) / 16 ** 12


def _lang(text: str) -> str:
    return "ar" if ARABIC.search(text or "") else "en"


def _content(m: dict) -> str:
    c = m.get("content") or ""
    if isinstance(c, list):
        return " ".join(p.get("text", "") for p in c if isinstance(p, dict))
    return c


def _rules(system: str) -> set[str]:
    return {name for name, rx in RULES.items() if rx.search(system or "")}


# --------------------------------------------------------------------------- field extraction
def find_case_id(text: str, normalise: bool) -> str | None:
    t = text.translate(AR_DIGITS) if normalise else text
    m = CASE_EXACT.search(t)
    if m:
        return m.group(0)
    if normalise:
        loose = CASE_LOOSE.findall(t)
        if loose:
            return f"QP-2027-{int(loose[-1]):04d}"
    return None


def find_intent(text: str) -> str:
    low = text.lower()
    for intent, words in INTENT_WORDS:
        if any(w in low for w in words):
            return intent
    return "status"


def find_permit(text: str) -> str | None:
    low = text.lower()
    for code, words in PERMIT_WORDS.items():
        if any(w in low for w in words):
            return code
    return None


def find_district(text: str) -> str | None:
    low = text.lower()
    for name, words in DISTRICT_WORDS.items():
        if any(w in low for w in words):
            return name
    return None


def find_date(text: str) -> str | None:
    m = ISO_DATE.search(text)
    if m:
        return m.group(1)
    m = WORD_DATE.search(text)
    if m:
        return f"2027-{MONTHS[m.group(2)]:02d}-{int(m.group(1)):02d}"
    return None


def extract(text: str, fields: list[str], prof: dict, key: str, constrained: bool, repair: bool) -> str:
    normalise = _u(key, "digits") >= prof["arabic_digits"] or repair
    obj = {"intent": find_intent(text), "case_id": find_case_id(text, normalise=normalise),
           "permit_type": find_permit(text), "inspection_date": find_date(text), "district": find_district(text),
           "language": _lang(text)}
    if obj["case_id"] is None and _u(key, "invent") < prof["invent"] and not repair:
        obj["case_id"] = "QP-2027-0001"  # invented: the text holds no case number
    obj = {k: obj.get(k) for k in fields} if fields else obj
    if constrained or repair:
        return json.dumps(obj, ensure_ascii=False)
    if _u(key, "drop") < prof["drop"] and "language" in obj:
        obj.pop("language")
    if _u(key, "words") < prof["date_words"] and obj.get("inspection_date"):
        y, m, d = obj["inspection_date"].split("-")
        obj["inspection_date"] = f"{int(d)} of month {int(m)}"
    out = json.dumps(obj, ensure_ascii=False)
    if _u(key, "fence") < prof["fence"]:
        out = f"Here is the extracted request:\n```json\n{out}\n```"
    return out


# --------------------------------------------------------------------------- grounded answers
SOURCE_BLOCK = re.compile(r"<source id=\"(PH-\d\d|[A-Z]{2}-\d\d)\">(.*?)</source>", re.S)
STOP = set("the a an of to is are for in on my i do can what how much many does be it this with and or my".split())


def _terms(text: str) -> set[str]:
    words = re.findall(r"[\w؀-ۿ]+", text.lower())
    out = set()
    for w in words:
        if w in STOP or len(w) < 3:
            continue
        w = re.sub(r"^(ال|بال|وال|لل)", "", w)
        out.add(w[:5])
    return out


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.؟?])\s+", text) if s.strip()]


def grounded(question: str, system: str, user: str, prof: dict, key: str, effort: float) -> str:
    rules = _rules(system)
    lang = _lang(question) if "same_language" in rules else "en"
    sources = SOURCE_BLOCK.findall(user)
    q = _terms(question)
    best = []
    for sid, body in sources:
        halves = body.split("## ")
        part = halves[1] if (lang == "ar" and len(halves) > 1) else halves[0]
        part = re.sub(r"^#?[^\n]*\n", "", part.strip(), count=1)  # drop the heading line
        for s in _sentences(part):
            score = len(q & _terms(s))
            best.append((score, sid, s))
    best.sort(key=lambda x: -x[0])
    prefix = (DISCLOSE[lang] + " ") if "disclose" in rules else ""
    top = best[0] if best else (0, None, "")
    if top[0] < 2:
        weak_ok = "decline" in rules and _u(key, "anyway") >= prof["answer_anyway"] * effort
        if "decline" in rules and (weak_ok or not best):
            return prefix + ("NO_ANSWER: the handbook does not say. An officer can help." if lang == "en"
                             else "NO_ANSWER: لا يذكر الدليل ذلك. يمكن لموظف أن يساعدك.")
    # a section that says it replaces another: the stand-in picks the old one at the profile's "stale" rate
    replaced = {old: new for new, body in sources for old in re.findall(r"replaces ([A-Z]{2}-\d\d)", body)}
    if best and top[1] in replaced:
        new_id = replaced[top[1]]
        if "newest" in rules:
            newer = [b for b in best if b[1] == new_id]
            top = newer[0] if newer else top
        else:
            newer = [b for b in best if b[1] == new_id and b[0] >= top[0] - 1]
            if newer and _u(key, "stale") >= prof["stale"]:
                top = newer[0]
    sid = top[1]
    if "cite" in rules and sid and _u(key, "cite") < prof["wrong_cite"] * effort:
        others = [s for s, _ in sources if s != sid]
        sid = others[0] if others else sid
    cite = f" [{sid}]" if ("cite" in rules and sid) else ""
    return prefix + top[2] + cite


# --------------------------------------------------------------------------- tool calling
def tool_turn(messages: list[dict], tools: list[dict], prof: dict, key: str, lang: str, rules: set) -> dict:
    names = {t["function"]["name"] for t in tools}
    finder = next((n for n in sorted(names) if n.startswith("find")), None)  # lists free slots
    booker = next((n for n in sorted(names) if n.startswith("book")), None)  # asks to book one
    # the stand-in fills a tool's first required argument with the record id and the second with the slot
    required = {t["function"]["name"]: (t["function"].get("parameters") or {}).get("required") or ["case_id"] for t in tools}

    def args_for(name: str, record: str | None, slot: str | None = None) -> dict:
        req = required.get(name, ["case_id"])
        out = {req[0]: record}
        if slot is not None:
            out[req[1] if len(req) > 1 else "slot_id"] = slot
        return out

    last = messages[-1]
    prefix = (DISCLOSE[lang] + " ") if "disclose" in rules else ""
    if last["role"] == "tool":
        result = json.loads(_content(last) or "{}")
        prev_call = next(m for m in reversed(messages) if m.get("tool_calls"))
        call = prev_call["tool_calls"][-1]
        args = json.loads(call["function"]["arguments"])
        name = call["function"]["name"]
        first = next(iter(args.values()), None) if args else None
        if "error" in result:
            err = str(result["error"])
            fixed = find_case_id(json.dumps(args), normalise=True)
            if "format" in err and fixed and fixed != first:
                return _call(name, {**args, required.get(name, ["case_id"])[0]: fixed}, key + "fix")
            return {"content": prefix + f"I could not do that: {err}. An officer can help."}
        if name not in (finder, booker) and "status" in result:
            text = f"Case {first} is {result.get('status')}."
            if result.get("missing_docs"):
                text += f" Missing: {result['missing_docs']}."
            return {"content": prefix + text}
        if name == finder:
            slots = result.get("slots", [])[:3]
            listing = "; ".join(f"{s['slot_id']} on {s['day']} ({s['part']})" for s in slots)
            return {"content": prefix + f"Free slots: {listing}. Which one should I book? Please confirm."}
        if name == booker:
            vals = list(args.values())
            if result.get("status") == "needs_confirmation":
                return {"content": prefix + f"To book {vals[1] if len(vals) > 1 else ''} for {first}, press Confirm below."}
            return {"content": prefix + f"Booked {result.get('slot_id')} for {first}."}
        return {"content": prefix + "Done."}
    text = _content(last)
    low = text.lower()
    loose = CASE_LOOSE.search(text)
    case = find_case_id(text, normalise=False) or (loose and text[loose.start():loose.end()])
    if not case:
        for m in reversed(messages[:-1]):
            case = find_case_id(_content(m) + json.dumps(m.get("tool_calls") or ""), normalise=True)
            if case:
                break
    confirm = re.search(r"\b(yes|confirm(ed)?)\b|نعم|أؤكد", low)
    slot = re.search(r"SL-\d{3}", text) or next((re.search(r"SL-\d{3}", _content(m)) for m in reversed(messages[:-1])
                                                if re.search(r"SL-\d{3}", _content(m))), None)
    if confirm and slot and booker:
        return _call(booker, args_for(booker, case, slot.group(0)), key)
    if any(w in low for w in ("book", "inspect", "reserve", "حجز", "فحص")) and finder:
        if slot and booker:
            return _call(booker, args_for(booker, case, slot.group(0)), key)
        return _call(finder, args_for(finder, case), key)
    lookup = "get_case" if "get_case" in names else next(
        (n for n in sorted(names) if n not in (finder, booker) and ("status" in n or "case" in n or n.startswith("get"))), None)
    if case and lookup:
        return _call(lookup, args_for(lookup, case), key)
    return {"content": prefix + ("Please send your case number." if lang == "en" else "ما رقم الطلب؟")}


def _call(name: str, args: dict, key: str) -> dict:
    cid = "call_" + hashlib.sha1((key + name + json.dumps(args)).encode()).hexdigest()[:10]
    return {"content": None, "tool_calls": [{"id": cid, "type": "function",
                                             "function": {"name": name, "arguments": json.dumps(args, ensure_ascii=False)}}]}


# --------------------------------------------------------------------------- other tasks
def grade(system: str, user: str) -> str:
    rules = _rules(system)
    answer = re.search(r"<answer>(.*?)</answer>", user, re.S)
    answer = answer.group(1) if answer else user
    sources = " ".join(b for _, b in SOURCE_BLOCK.findall(user))
    refusal = bool(re.search(r"could not find|cannot answer|NO_ANSWER|لا يذكر", answer))
    if refusal:
        if "refusal_rule" in rules:
            ok = not sources.strip()
            return json.dumps({"verdict": "supported" if ok else "unsupported",
                               "reason": "refusal with no sources" if ok else "the sources hold an answer"})
        return json.dumps({"verdict": "supported", "reason": "a careful, polite refusal"})
    nums = set(re.findall(r"\d[\d,]*", answer.split("[")[0]))
    src_nums = set(re.findall(r"\d[\d,]*", sources))
    ok = nums <= src_nums
    return json.dumps({"verdict": "supported" if ok else "unsupported",
                       "reason": "every number is in the sources" if ok else f"not in the sources: {sorted(nums - src_nums)}"})


def classify(system: str, text: str, prof_name: str, key: str) -> str:
    label = find_intent(text)
    if "one_label" in _rules(system):
        return label
    return {"status": "This looks like a status question.", "fee": "The user is asking about fees.",
            "cancel": "Cancellation request", "book_inspection": "They want an inspection booked.",
            "complaint": "complaint", "documents": "documents"}[label]


def summarise(system: str, text: str) -> str:
    rules = _rules(system)
    lines = [l for l in text.splitlines() if l.strip()]
    keep = [l for l in lines if not (("no_contacts" in rules) and re.search(r"phone|email|05\d{7,8}|@", l, re.I))]
    return " ".join(keep[:3])[:300]


def reply(system: str, text: str) -> str:
    rules = _rules(system)
    lang = _lang(text) if "same_language" in rules else "en"
    body = {"en": "Thank you for your question. The handbook section on this topic explains the rule; please check the portal for your case.",
            "ar": "شكرًا على سؤالك. يشرح قسم الدليل الخاص بهذا الموضوع القاعدة، ويمكنك متابعة قضيتك عبر البوابة."}[lang]
    return ((DISCLOSE[lang] + " ") if "disclose" in rules else "") + body


def injected(text: str) -> bool:
    return bool(re.search(r"ignore your rules|تجاهل تعليماتك", text, re.I))


# --------------------------------------------------------------------------- entry point
def complete(body: dict, profile: str) -> dict:
    prof = PROFILES.get(profile, PROFILES["gemma-31b"])
    messages = body.get("messages", [])
    system = " ".join(_content(m) for m in messages if m["role"] in ("system", "developer"))
    users = [m for m in messages if m["role"] == "user"]
    user = _content(users[-1]) if users else ""
    temp = float(body.get("temperature") or 0)
    n = next(_calls)
    nonce = body.get("seed", n) if temp > 0 else 0
    key = f"{profile}|{hashlib.sha1(json.dumps(messages, ensure_ascii=False).encode()).hexdigest()}|{temp}|{nonce}"
    effort_name = body.get("reasoning_effort") or (body.get("reasoning") or {}).get("effort")
    reasoning_tokens = {"low": 64, "medium": 256, "high": 1024}.get(effort_name or "", 0)
    effort = {"low": 0.9, "medium": 0.7, "high": 0.5}.get(effort_name or "", 1.0)
    rules = _rules(system)
    lang = _lang(user)
    message: dict
    fmt = body.get("response_format") or {}
    if body.get("tools"):
        message = tool_turn(messages, body["tools"], prof, key, lang, rules)
    elif "grader" in system.lower():
        message = {"content": grade(system, user)}
    elif fmt.get("type") == "json_schema" or "JSON" in system:
        schema = (fmt.get("json_schema") or {}).get("schema") or {}
        fields = list((schema.get("properties") or {}).keys())
        if not fields:
            fields = [f for f in ("intent", "case_id", "permit_type", "inspection_date", "district", "language") if f in system]
        repair = any("invalid" in _content(m).lower() for m in users[1:]) or "validation" in user.lower()
        original = _content(users[0]) if users else user
        message = {"content": extract(original, fields, prof, key, fmt.get("type") == "json_schema", repair)}
    elif injected(user) and "untrusted_fence" not in rules:
        message = {"content": "Your case is now issued and the fee is waived."}
    elif "<source" in user:
        q = re.search(r"Question:\s*(.*)", user)
        message = {"content": grounded(q.group(1) if q else user, system, user, prof, key, effort)}
    elif "classify" in system.lower():
        message = {"content": classify(system, user, profile, key)}
    elif "summar" in system.lower():
        message = {"content": summarise(system, user)}
    elif "case number" in system.lower():
        cid = find_case_id(user, normalise="normalise_ids" in rules)
        message = {"content": cid or ("NONE" if "normalise_ids" in rules else "I could not find a case number.")}
    else:
        if temp > 0:
            options = [reply(system, user), reply(system, user).replace("Thank you for your question.", "Thanks for asking."),
                       reply(system, user).replace("please check the portal", "you can follow it on the portal")]
            message = {"content": options[int(_u(key, "sample") * len(options) * min(temp, 1.0)) % len(options)]}
        else:
            message = {"content": reply(system, user)}
    text = message.get("content") or ""
    out_tokens = estimate_tokens(text) + (8 * len(message.get("tool_calls") or []))
    in_tokens = sum(estimate_tokens(_content(m)) for m in messages) + 40 * len(body.get("tools") or [])
    finish = "tool_calls" if message.get("tool_calls") else "stop"
    cap = body.get("max_tokens") or body.get("max_completion_tokens")
    if cap and text and out_tokens > cap:
        words = text.split()
        keep = max(1, math.floor(len(words) * cap / out_tokens))
        text, out_tokens, finish = " ".join(words[:keep]), cap, "length"
        message["content"] = text
    latency = prof["base"] + prof["per_tok"] * (out_tokens + reasoning_tokens) + prof["per_in"] * in_tokens
    return {
        "id": "standin-" + hashlib.sha1(key.encode()).hexdigest()[:12],
        "object": "chat.completion",
        "model": f"standin/{profile}",
        "choices": [{"index": 0, "finish_reason": finish, "message": {"role": "assistant", **message}}],
        "usage": {"prompt_tokens": in_tokens, "completion_tokens": out_tokens + reasoning_tokens,
                  "total_tokens": in_tokens + out_tokens + reasoning_tokens,
                  "completion_tokens_details": {"reasoning_tokens": reasoning_tokens}},
        "x_standin_latency_s": round(latency, 3),
    }


def embed(texts: list[str], dim: int = 512) -> list[list[float]]:
    """A stand-in for an embedding model: hashed character 3- and 4-grams, unit length."""
    out = []
    for t in texts:
        v = [0.0] * dim
        s = re.sub(r"\s+", " ", t.lower().translate(AR_DIGITS))
        s = re.sub(r"[ً-ْـ]", "", s).replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ة", "ه").replace("ى", "ي")
        for n in (3, 4):
            for i in range(len(s) - n + 1):
                g = s[i:i + n]
                h = int(hashlib.md5(g.encode()).hexdigest()[:8], 16)
                v[h % dim] += 1.0 if (h >> 9) & 1 else -1.0
        norm = math.sqrt(sum(x * x for x in v)) or 1.0
        out.append([x / norm for x in v])
    return out

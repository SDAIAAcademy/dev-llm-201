"""A small provider-neutral model gateway for the DEV-LLM-201 labs.

Application code names an alias ("gemma-31b"), never a provider or a model id. gateway.toml maps
each alias to a provider and a model, so swapping a model is a change to that file only. Every
call returns the same provider-neutral Reply, whatever the provider.

Without a key (or with DESK_PROVIDER=standin) every request goes to standin.py, a scripted
stand-in that is not a language model; Reply.provider is then "standin" and every number it
produces is scripted. Production gateways (LiteLLM, agentgateway) do the same job with more
providers, budgets and logging.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import time
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

import httpx

import standin

LABS = Path(__file__).resolve().parent
CONFIG_FILE = LABS / "gateway.toml"
CACHE = LABS / "cache"


def _load_env() -> None:
    env = LABS / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))


_load_env()


def config(path: Path | None = None) -> dict:
    return tomllib.loads((path or CONFIG_FILE).read_text(encoding="utf-8"))


def use_config(path: Path) -> None:
    """Point the gateway at another alias file (Lab 1.1 works on its own copy)."""
    global CONFIG_FILE
    CONFIG_FILE = Path(path)


def mode() -> str:
    """'live' when the provider's key is set and DESK_PROVIDER is not 'standin'."""
    if os.environ.get("DESK_PROVIDER", "").lower() == "standin":
        return "standin"
    key_env = config()["providers"]["openrouter"]["key_env"]
    return "live" if os.environ.get(key_env) else "standin"


LEDGER = {"calls": 0, "input_tokens": 0, "output_tokens": 0, "latency_s": 0.0, "cached": 0}


@dataclass
class Reply:
    """The provider-neutral reply every call returns."""
    text: str
    tool_calls: list[dict] = field(default_factory=list)  # [{"id", "name", "arguments": dict}]
    stop: str = "stop"            # stop | length | tool_calls | error
    input_tokens: int = 0
    output_tokens: int = 0
    reasoning_tokens: int = 0
    latency_s: float = 0.0
    model: str = ""
    alias: str = ""
    provider: str = ""
    raw: dict = field(default_factory=dict, repr=False)

    @property
    def message(self) -> dict:
        """The assistant message to append to the history (chat-message shape)."""
        return self.raw["choices"][0]["message"]


def _standin_handler(request: httpx.Request) -> httpx.Response:
    body = json.loads(request.content or b"{}")
    profile = request.headers.get("x-standin-profile", "gemma-31b")
    if request.url.path.endswith("/embeddings"):
        inputs = body["input"] if isinstance(body["input"], list) else [body["input"]]
        data = [{"index": i, "embedding": v} for i, v in enumerate(standin.embed(inputs))]
        return httpx.Response(200, json={"object": "list", "data": data, "model": "standin/ngram"})
    if request.url.path.endswith("/chat/completions"):
        return httpx.Response(200, json=standin.complete(body, profile))
    return httpx.Response(404, json={"error": {"message": f"the stand-in does not serve {request.url.path}"}})


def http_client(alias: str | None = None, transport: httpx.BaseTransport | None = None, timeout: float = 60) -> httpx.Client:
    """An HTTP client for the provider behind an alias. Stand-in mode answers locally."""
    cfg = config()
    a = cfg["aliases"][alias or cfg["default"]]
    p = cfg["providers"][a["provider"]]
    headers = {"x-standin-profile": alias or cfg["default"]}
    if mode() == "live":
        headers["Authorization"] = f"Bearer {os.environ[p['key_env']]}"
        return httpx.Client(base_url=p["base_url"], headers=headers, timeout=timeout, transport=transport)
    return httpx.Client(base_url=p["base_url"], headers=headers, timeout=timeout,
                        transport=transport or httpx.MockTransport(_standin_handler))


def _post(alias: str, body: dict, retries: int = 4) -> tuple[dict, float, bool]:
    cfg = config()
    key = hashlib.sha256(json.dumps([cfg["aliases"][alias], body], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    cached = CACHE / f"{key[:32]}.json"
    if mode() == "live" and cached.exists() and os.environ.get("DESK_CACHE", "1") == "1":
        data = json.loads(cached.read_text(encoding="utf-8"))
        return data, data.get("x_latency_s", 0.0), True
    with http_client(alias) as client:
        for attempt in range(retries + 1):
            t0 = time.perf_counter()
            try:
                r = client.post("/chat/completions", json=body)
            except httpx.TransportError:
                if attempt == retries:
                    raise
                time.sleep(min(2 ** attempt, 20) + random.random())
                continue
            if r.status_code in (429, 500, 502, 503, 504) and attempt < retries:
                wait = float(r.headers.get("retry-after", 2 ** attempt))
                time.sleep(min(wait, 30) + random.random())
                continue
            if r.status_code in (401, 403):
                raise PermissionError(f"the provider refused the key ({r.status_code}): check {cfg['providers']['openrouter']['key_env']} "
                                      "in labs/.env, or set DESK_PROVIDER=standin to run on the stand-in")
            r.raise_for_status()
            data = r.json()
            latency = data.get("x_standin_latency_s", time.perf_counter() - t0)
            if mode() == "live":
                data["x_latency_s"] = latency
                CACHE.mkdir(exist_ok=True)
                cached.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            return data, latency, False
    raise RuntimeError("unreachable")


def chat(messages: list[dict], alias: str | None = None, **params) -> Reply:
    """One Chat Completions call through the gateway, answered as a provider-neutral Reply.

    params are passed on: temperature, max_tokens, tools, response_format, reasoning_effort, seed.
    An alias that fails after its retries falls back to the aliases in its `fallbacks` list."""
    cfg = config()
    alias = alias or cfg["default"]
    tried = [alias] + list(cfg["aliases"][alias].get("fallbacks", []))
    last_error: Exception | None = None
    for a in tried:
        body = {"model": cfg["aliases"][a]["model"], "messages": messages,
                **{k: v for k, v in params.items() if v is not None}}
        try:
            data, latency, was_cached = _post(a, body)
            break
        except httpx.HTTPError as e:
            last_error = e
    else:
        raise RuntimeError(f"every alias failed: {tried}") from last_error
    choice = data["choices"][0]
    msg = choice["message"]
    usage = data.get("usage") or {}
    calls = [{"id": c["id"], "name": c["function"]["name"], "arguments": json.loads(c["function"]["arguments"] or "{}")}
             for c in (msg.get("tool_calls") or [])]
    reply = Reply(text=msg.get("content") or "", tool_calls=calls, stop=choice.get("finish_reason") or "stop",
                  input_tokens=usage.get("prompt_tokens", 0), output_tokens=usage.get("completion_tokens", 0),
                  reasoning_tokens=(usage.get("completion_tokens_details") or {}).get("reasoning_tokens", 0) or 0,
                  latency_s=float(latency), model=data.get("model", body["model"]), alias=a,
                  provider="standin" if mode() == "standin" else cfg["aliases"][a]["provider"], raw=data)
    LEDGER["calls"] += 1
    LEDGER["cached"] += int(was_cached)
    LEDGER["input_tokens"] += reply.input_tokens
    LEDGER["output_tokens"] += reply.output_tokens
    LEDGER["latency_s"] = round(LEDGER["latency_s"] + reply.latency_s, 3)
    return reply


def stream(messages: list[dict], alias: str | None = None, **params):
    """Yield the reply's text in pieces as they arrive (server-sent events in live mode)."""
    cfg = config()
    alias = alias or cfg["default"]
    if mode() == "standin":
        text = standin.complete({"messages": messages, **params}, alias)["choices"][0]["message"]["content"] or ""
        time.sleep(standin.PROFILES.get(alias, standin.PROFILES["gemma-31b"])["base"] / 10)
        for word in text.split(" "):
            time.sleep(0.01)
            yield word + " "
        return
    body = {"model": cfg["aliases"][alias]["model"], "messages": messages, "stream": True, **params}
    with http_client(alias) as client, client.stream("POST", "/chat/completions", json=body) as r:
        r.raise_for_status()
        for line in r.iter_lines():
            if not line.startswith("data: ") or line == "data: [DONE]":
                continue
            delta = json.loads(line[6:])["choices"][0].get("delta", {}).get("content")
            if delta:
                yield delta


def embed(texts: list[str]) -> list[list[float]]:
    """Embeddings from the configured embedding model; the n-gram stand-in without a key."""
    cfg = config()
    e = cfg["embeddings"]
    with http_client() as client:
        r = client.post("/embeddings", json={"model": e["model"], "input": texts})
        r.raise_for_status()
        return [d["embedding"] for d in sorted(r.json()["data"], key=lambda d: d["index"])]


def price(alias: str, reply: Reply) -> float:
    """US dollars for one reply at the paid price of the alias's model (data/price_sheet.json)."""
    sheet = json.loads((LABS / "data" / "price_sheet.json").read_text(encoding="utf-8"))["models"]
    p = sheet[alias]
    return (reply.input_tokens * p["input_usd_per_m"] + reply.output_tokens * p["output_usd_per_m"]) / 1e6

# /// script
# requires-python = ">=3.11"
# dependencies = ["httpx>=0.28", "pydantic>=2.11", "numpy>=2.0", "pandas>=2.2"]
# ///
# %% [markdown]
# # Lab 1.3 · Streaming, retries and rate limits
#
# Day 1 · Session 3 (Streaming, retries and rate limits) · 35 min.
#
# Free routes are shared: they answer 429 when busy and 503 when a host is down. You stream a reply, then write the
# part of a client that keeps the desk running: which errors to retry, how long to wait, how to stay under 20
# requests a minute, and when to give up on one model and try the next.
#
# **Reference state.** A scripted test server (`FlakyServer` below) that fails in a known order, so every run is the
# same. Nothing from another lab.
#
# **Tasks**
# - [ ] 1 · Stream a reply and time the first token (7')
# - [ ] 2 · Sort ten errors: retry or not (6')
# - [ ] 3 · Retry with backoff, jitter and Retry-After (9')
# - [ ] 4 · A client-side limit of 20 requests a minute (7')
# - [ ] 5 · Fall back after the retries run out (6')
# - [ ] ✱ Stretch · Stop a stream when the user leaves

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

import random
import time
import httpx
import desk as D
import gateway as G
print("mode:", G.mode(), "| quick:", D.QUICK)

MESSAGES = [{"role": "system", "content": "You are Rafeef, the permits help desk assistant."},
            {"role": "user", "content": "What documents does a food truck permit need?"}]

# %% [markdown]
# ## 1 · Stream a reply and time the first token (7')
#
# A streamed reply arrives in pieces. What a person feels as speed is the **time to the first piece**, not the time
# to the last.
#
# ✏️ **Exercise** · Write `timed_stream(messages)` that consumes `G.stream(messages)` and returns
# `(seconds_to_first_piece, seconds_to_last_piece, text)`.

# %%
def timed_stream(messages):
    # BEGIN SOLUTION
    t0, first, parts = time.perf_counter(), None, []
    for piece in G.stream(messages):
        if first is None:
            first = time.perf_counter() - t0
        parts.append(piece)
    return first, time.perf_counter() - t0, "".join(parts)
    # END SOLUTION


try:
    ttft, total, text = timed_stream(MESSAGES)
    print(f"first piece after {ttft:.2f} s, last after {total:.2f} s ({G.mode()})\n{text}")
    D.check(ttft < total, "the first piece arrives before the last")
except NotImplementedError:
    print("✏️ timed_stream() is not written yet")

# %% [markdown]
# ## 2 · Sort ten errors: retry or not (6')
#
# Retrying a request that can never succeed wastes the quota and hides the bug.
#
# ✏️ **Exercise** · `should_retry(status)` returns True for an error that may pass on a later attempt (rate limited,
# server errors, a gateway timeout) and False for one that will fail again (a bad request, a bad key, a missing
# model, an invalid body). `None` stands for a network timeout.

# %%
ERRORS = [400, 401, 403, 404, 422, 429, 500, 502, 503, None]


def should_retry(status: int | None) -> bool:
    # BEGIN SOLUTION
    return status is None or status == 429 or 500 <= status < 600
    # END SOLUTION


try:
    sorted_errors = {s: should_retry(s) for s in ERRORS}
except NotImplementedError:
    sorted_errors = {s: s in (429, 500, 502, 503, None) for s in ERRORS}
print(sorted_errors)
D.check([s for s, r in sorted_errors.items() if r] == [429, 500, 502, 503, None], "retry 429, 5xx and timeouts only")

# %% [markdown]
# ## 3 · Retry with backoff, jitter and Retry-After (9')
#
# `FlakyServer(script)` answers each request with the next status of its script: 429 comes with a `Retry-After`
# header, 200 with a normal reply.
#
# ✏️ **Exercise** · Write `post_with_retry(client, body, retries=4, base=0.1)`: post to `/chat/completions`; on a
# status that `should_retry` accepts, wait `Retry-After` seconds when the server sent it, otherwise
# `base * 2**attempt` plus a random jitter of up to `base`; after `retries` retries raise the last error. A status
# that is not retried raises at once. Return `(response_json, attempts)`.

# %%
class FlakyServer(httpx.BaseTransport):
    """A test server that fails in the order of its script, then answers."""

    def __init__(self, script):
        self.script, self.calls = list(script), 0

    def handle_request(self, request):
        status = self.script[min(self.calls, len(self.script) - 1)]
        self.calls += 1
        if status == 200:
            return httpx.Response(200, json={"choices": [{"message": {"role": "assistant", "content": "ok"},
                                                          "finish_reason": "stop"}], "usage": {}})
        headers = {"retry-after": "1"} if status == 429 else {}
        return httpx.Response(status, headers=headers, json={"error": {"code": status}})


def flaky_client(script):
    return httpx.Client(base_url="https://test.invalid/v1", transport=FlakyServer(script))


def post_with_retry(client, body, retries: int = 4, base: float = 0.1):
    # BEGIN SOLUTION
    for attempt in range(retries + 1):
        r = client.post("/chat/completions", json=body)
        if r.status_code == 200:
            return r.json(), attempt + 1
        if not should_retry(r.status_code) or attempt == retries:
            r.raise_for_status()
        wait = r.headers.get("retry-after")
        time.sleep(float(wait) if wait else base * 2 ** attempt + random.uniform(0, base))
    # END SOLUTION


# %%
BODY = {"model": "any", "messages": MESSAGES}
try:
    t0 = time.perf_counter()
    data, attempts = post_with_retry(flaky_client([429, 503, 200]), BODY)
    waited = time.perf_counter() - t0
    print("attempts:", attempts, "| waited", round(waited, 2), "s")
    D.check(attempts == 3 and waited >= 1.0, "429 then 503 then success, Retry-After honoured")
    try:
        post_with_retry(flaky_client([400, 200]), BODY)
        D.check(False, "a 400 must not be retried")
    except httpx.HTTPStatusError as e:
        D.check(e.response.status_code == 400, "a 400 fails at once")
except NotImplementedError:
    print("✏️ post_with_retry() is not written yet")

# %% [markdown]
# ## 4 · A client-side limit of 20 requests a minute (7')
#
# The free route allows 20 requests a minute. A limiter in the client waits before the provider has to refuse.
#
# ✏️ **Exercise** · Complete `Limiter.wait()`: keep the times of the requests of the last `per` seconds; when there are
# already `rate` of them, sleep until the oldest is `per` seconds old. The clock and the sleep are passed in, so the
# check below runs a simulated minute in no time.

# %%
class Limiter:
    def __init__(self, rate=20, per=60.0, now=time.monotonic, sleep=time.sleep):
        self.rate, self.per, self.now, self.sleep, self.sent = rate, per, now, sleep, []

    def wait(self):
        # BEGIN SOLUTION
        t = self.now()
        self.sent = [s for s in self.sent if t - s < self.per]
        if len(self.sent) >= self.rate:
            self.sleep(self.per - (t - self.sent[0]))
            t = self.now()
            self.sent = [s for s in self.sent if t - s < self.per]
        self.sent.append(t)
        # END SOLUTION


class FakeClock:
    def __init__(self):
        self.t = 0.0

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += max(0.0, s)


clock = FakeClock()
lim = Limiter(20, 60.0, now=clock.now, sleep=clock.sleep)
try:
    for _ in range(25):
        lim.wait()
        clock.t += 0.5  # each request takes half a second
    print("25 requests took", clock.t, "simulated seconds")
    D.check(clock.t >= 60, "the 21st request waited for the minute to pass")
except NotImplementedError:
    print("✏️ Limiter.wait() is not written yet")

# %% [markdown]
# ## 5 · Fall back after the retries run out (6')
#
# ✏️ **Exercise** · Write `with_fallback(clients, body)`: try `post_with_retry` on each `(alias, client)` in order and
# return `(alias, response_json)` from the first that succeeds; raise when all fail.

# %%
def with_fallback(clients, body):
    # BEGIN SOLUTION
    last = None
    for alias, client in clients:
        try:
            data, _ = post_with_retry(client, body, retries=1, base=0.05)
            return alias, data
        except httpx.HTTPStatusError as e:
            last = e
    raise RuntimeError("every model failed") from last
    # END SOLUTION


try:
    alias, data = with_fallback([("gemma-31b", flaky_client([503, 503, 503])), ("gemma-26b-a4b", flaky_client([200]))], BODY)
    print("answered by", alias)
    D.check(alias == "gemma-26b-a4b", "the second model answered when the first kept failing")
except NotImplementedError:
    print("✏️ with_fallback() is not written yet")

# %% [markdown]
# 🔍 The course's `gateway.py` does steps 3 and 5 for you (read `_post` and `chat`). Now you know what it does, and
# where to look when a call takes 30 seconds.

# %% [markdown]
# ## ✱ Stretch · Stop a stream when the user leaves
#
# Leaving the loop over `G.stream` early closes the connection; the provider stops generating.

# %%
def first_pieces(n: int) -> str:
    # BEGIN SOLUTION
    out = []
    for i, piece in enumerate(G.stream(MESSAGES)):
        out.append(piece)
        if i + 1 == n:
            break
    return "".join(out)
    # END SOLUTION


try:
    print(repr(first_pieces(5)))
except NotImplementedError:
    pass

# %% [markdown]
# ## Checkpoint
#
# 1. A request fails with 401. How many times should the client retry it?
#    <details><summary>Answer</summary>None: a bad key fails every time. Fix the key.</details>
# 2. The server sent `Retry-After: 1`. Why wait that long rather than your own backoff?
#    <details><summary>Answer</summary>The server knows when it will accept the request again; retrying sooner earns another 429.</details>
# 3. A reply streams its first piece after 0.6 s and its last after 4 s. Which number does the applicant feel?
#    <details><summary>Answer</summary>The 0.6 s to the first piece: text starts to appear then.</details>

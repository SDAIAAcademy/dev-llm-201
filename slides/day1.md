---
course: "Building Applications on Language Models"
code: "DEV-LLM-201"
version: "2027.1.0"
deck: "day1"
day: 1
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/dev-llm-201/slides/day1.html"
---

# Building Applications on Language Models

## Day 1: Calling models without lock-in

Three API shapes, one gateway, the settings that change an answer, and a client that survives the network

#### [day1#title] Calling models without lock-in

*SDAIA Academy · Building Applications on Language Models*

Day 1: Three API shapes, one gateway, the settings that change an answer, and a client that survives the network

AI Engineering Track · 4 teaching days + capstone day · 4 sessions · 4 labs · DEV-LLM-201

#### [day1#four-days-one-assistant] Four days build one help-desk assistant; the fifth defends it

*The course at a glance*

- **Day 1 · Calls.** Three API shapes, one gateway, settings, a client that survives the network, prompts as versioned files.
- **Day 2 · Data and tools.** Untrusted text, validated outputs, typed tools, confirmation before a write.
- **Day 3 · Grounding.** Workflows first, prompt or retrieval, two kinds of search, citations and refusals.
- **Day 4 · Measuring.** Error analysis, a small evaluation set, code checks and a grader, a model choice.

> **Capstone day.** A grounded bilingual help-desk assistant in a public repository, whose README reports a 30-case evaluation from two runs and a model choice, defended in ten minutes.

#### [day1#ai-policy] AI off for the first raw call and the supervised check, a tutor in the labs, anything in the capstone

*How this course uses AI*

- **AI off.** The first raw API call in Lab 1.1, and the supervised check on the capstone day.
- **AI tutor.** In the labs an assistant may explain an error or an idea. It does not write your solution.
- **AI full.** In the capstone any tool is allowed, because you defend every line live.

> **Data first.** Before any file reaches a model, you check its classification. Lab 1.1 starts there.

#### [day1#al-qatad-help-desk] Al-Qatad's permits help desk and its assistant, Rafeef

*One case study all week*

A fictional city municipality issues four public space permits: food truck, street filming, temporary tent and community event. You build **Rafeef** (رفيف), the desk's bilingual assistant.

- **Policy handbook.** 18 sections, each in English and Arabic: permits, fees, inspections, appeals, personal data.
- **Case database.** 160 cases, their status and missing documents, and the inspection slots of the coming weeks.
- **Citizens' requests.** Messages in Arabic and English that ask for a status, a fee, a booking or a complaint.

#### [day1#setup-check] Get a free key, then run the setup check

*Lab environment*

1. Create a free key at **openrouter.ai**. Put it in `labs/.env`, or in Colab's Secrets as `OPENROUTER_API_KEY`.
2. Run `00_setup_check.ipynb`. It prints which model answered.
3. No key, or a refused key? The labs run on a **scripted stand-in**: same code, rule-based answers, no model.

```bash
# file: terminal (local option)
git clone https://github.com/SDAIAAcademy/dev-llm-201
cd dev-llm-201/labs
cp .env.example .env    # paste your key
uv sync
uv run jupyter lab
```

#### [day1#agenda] Calling models without lock-in

*Today*

- **Session 1 · Three API shapes and gateways**: One request, three response shapes, and an alias that hides the provider
- **Session 2 · Sampling, reasoning effort and token limits**: The request settings that change what comes back and what it costs
- **Session 3 · Streaming, retries and rate limits**: A client that streams, retries what is worth retrying and stays under the limit
- **Session 4 · Templates, versions and diffs**: Prompts kept as versioned files, run against fixed inputs and compared by pass rate

### Session 1: Three API shapes and gateways

#### [day1#s1] Three API shapes and gateways

*Session 1*

- Classify the case data and name the endpoint each file may reach
- Make a raw model call without an SDK
- Read the chat-message, item-list and Open Responses shapes field by field

#### [day1#call-is-a-request] A model call is one HTTPS request with a JSON body

*What a model call is*

```python
# file: python
body = {"model": model, "temperature": 0,
        "messages": [
          {"role": "system", "content": rules},
          {"role": "user", "content": question}]}
r = client.post("/chat/completions", json=body)
r.raise_for_status()
reply = r.json()
```

- **Everything is in the body.** The model id, the messages, the settings. The model keeps no memory between calls: your code sends the history.
- **An SDK is a wrapper.** Every client library builds this request. When it fails, the status code and the body are what you read.

#### [day1#chat-message-shape] Chat Completions returns a list of choices, each with one message

*Shape 1 · chat-message*

```json
// file: response (abridged)
{"choices": [{"index": 0,
   "finish_reason": "stop",
   "message": {"role": "assistant",
               "content": "…",
               "tool_calls": null}}],
 "usage": {"prompt_tokens": 120,
           "completion_tokens": 30}}
```

- The text is in `choices[0].message.content`
- Why it stopped: `finish_reason` (`stop`, `length`, `tool_calls`)
- A tool call's arguments arrive as a **JSON string** inside the JSON
- Nearly every provider and gateway accepts this shape

#### [day1#item-list-shape] The Responses API returns a list of typed items

*Shape 2 · item-list*

```json
// file: response (abridged)
{"status": "completed",
 "output": [
   {"type": "reasoning", "summary": []},
   {"type": "message", "role": "assistant",
    "content": [{"type": "output_text",
                 "text": "…"}]}],
 "usage": {"input_tokens": 64,
           "output_tokens": 77}}
```

- One reply can hold several items: reasoning, a message, a function call
- The text is **not** always the first item: find the message
- The stop signal is the response's `status`
- Token fields are named `input_tokens` and `output_tokens`

#### [day1#open-responses-shape] Open Responses is an open specification of the item shape

*Shape 3 · provider-neutral*

| What the specification fixes | Why it matters |
| --- | --- |
| Every item has `id`, `type` and `status` | A client handles items the same way, whoever served them |
| Common item types: `message`, `function_call`, `reasoning` | Tool calls and text look the same on every provider |
| A provider's own item type carries its prefix and a colon, such as `acme:search_result` | A client can skip what it does not know |
| Streaming as named events (`response.completed`) | One stream parser for many providers |

#### [day1#gateway-aliases] The application names an alias; one file maps it to a model

*Without lock-in*

```toml
# file: gateway.toml (excerpt)
default = "gemma-31b"

[aliases.gemma-31b]
provider = "openrouter"
model = "google/gemma-4-31b-it:free"
fallbacks = ["gemma-26b-a4b"]
```

- **Code says what, the file says who.** `G.chat(messages, alias="gemma-31b")` never mentions a provider. Swapping a model is a one-line edit.
- **Gateways do this at scale.** A provider-neutral gateway (LiteLLM, agentgateway) adds keys, budgets and logs in one place.

#### [day1#classify-before-sending] A file's classification decides which model may receive it

*Before data leaves*

- The Data Classification Policy has four levels: **Top Secret, Secret, Restricted, Public**
- SDAIA's generative AI guidelines for government: employees do not enter data classified Restricted or higher into generative AI tools, and limit them to Public data
- Personal data also falls under the Personal Data Protection Law

- **The register comes first.** For every file: its level, and the endpoint allowed to receive it. Writing it takes minutes; a leak cannot be called back.

#### [day1#three-endpoints] Three endpoints, and what each may receive

*Al-Qatad's own rule*

| Endpoint | What it is | May receive |
| --- | --- | --- |
| **hosted-free** | A shared free route on a hosted provider | Public only |
| **entity-hosted** | An open-weight model the municipality runs on its own servers | Public; Restricted under the municipality's own approval |
| **none** | No model at all | What no answer ever needs |

> **A parallel example.** The municipality's Markets and Kiosks Desk keeps kiosk owners' bank details: they go to **none**, because no answer about a kiosk licence needs them.

#### [day1#check-shapes] What does the client do with an item it does not know?

*Checkpoint*

**Question:** A provider-neutral reply holds a `message` item and an item of type `acme:audit_note` that your client has never seen. What should the client do?

- A. Handle the message item and skip the unknown vendor item
- B. Reject the whole reply as malformed and retry it
- C. Show the audit note to the applicant with the answer
- D. Switch to the chat-message shape and send it again

#### [day1#lab-1-1] One gateway, three models

Lab 1.1 · 35 min

Classify the desk's files and record which endpoint may receive each, make the first call by hand without AI help, annotate three raw request and response pairs, then swap models behind one gateway by editing its file only.

[D1_1_one_gateway.ipynb](https://sdaiaacademy.github.io/dev-llm-201/labs/D1_1_one_gateway.ipynb)

- [ ] Classify six files and record the endpoint each may reach (6 min)
- [ ] The first raw call by hand, AI off (7 min)
- [ ] Annotate three raw pairs field by field (8 min)
- [ ] Three aliases in the gateway file, one calling function (7 min)
- [ ] Swap the model by editing the file only (7 min)
- [ ] ✱ Stretch: Give the default alias a fallback order for a busy free model

### Session 2: Sampling, reasoning effort and token limits

#### [day1#s2] Sampling, reasoning effort and token limits

*Session 2*

- Predict how temperature changes repeated answers
- Detect a reply cut by the token limit
- Price a setting in tokens before choosing it

#### [day1#recap-tokens] A model picks one token at a time; settings shape the pick

*Recap from FND-AIC-102*

1. **1 · Predict** a probability for every next token
2. **2 · Sample** one token, shaped by the settings
3. **3 · Append** and repeat
4. **4 · Stop** at an end token or the limit

Tokens are also the unit of price and of the context window. Arabic text usually takes more tokens than the same English text.

#### [day1#temperature] Temperature trades repeatability for variety

*Sampling settings*

- **0**: the most likely token almost every time; repeated calls barely differ
- **Higher**: less likely tokens get a chance; wording varies
- `top_p` cuts the tail of unlikely tokens
- A `seed` makes repeats more alike where the provider supports it

- **Not a guarantee.** Temperature 0 narrows the choice. It does not promise the same bytes on every provider or model version, so a program still checks what it reads.

#### [day1#token-limit-cuts] A reply cut by the token limit looks normal until you read the stop signal

*The limit you set*

**Kiosk owner:** What do I need to renew my kiosk licence?

**max_tokens = 12 (weak example):** To renew your kiosk licence, upload the trade certificate and

- **Read the stop signal.** `finish_reason == "length"` or `status == "incomplete"`: the reply was cut.
- **Never pass it on.** A cut JSON object does not parse; a cut sentence misleads. Raise the limit or ask for less.

#### [day1#reasoning-effort] Reasoning effort buys thinking with output tokens you pay for

*Hidden tokens*

- **Low.** Short hidden reasoning. Enough for lookups and extraction.
- **Medium.** More reasoning, more latency. For multi-step questions.
- **High.** The most tokens and the slowest reply. Rarely needed at a help desk.

> **Check the route.** Some models ignore `reasoning_effort`, some refuse it. Read the model's page before relying on it, and read the reasoning tokens in the usage field.

#### [day1#settings-per-task] Each kind of task gets its own settings, written down

*A parallel example*

| Kiosk desk task | Temperature | Max tokens | Effort | Because |
| --- | --- | --- | --- | --- |
| Read the licence number from a message | 0 | 40 | none | A program reads it |
| Write a renewal reminder an officer edits | 0.7 | 200 | none | Wording may vary |
| Explain a market rule from its text | 0 | 250 | low | Facts must match the source |

The table lives next to the prompts, so a reviewer sees why each call is set the way it is.

#### [day1#price-a-setting] Cost per request is tokens in and out times their prices

*Price before you choose*

```python
# file: python
usd = (reply.input_tokens * price_in
       + reply.output_tokens * price_out) / 1e6
```

| Paid route, per million tokens | In | Out |
| --- | --- | --- |
| Gemma 4 31B | 0.20 | 0.40 |
| Gemma 4 26B A4B | 0.0765 | 0.255 |
| Nemotron 3 Ultra | 0.50 | 2.20 |

US dollars, read from OpenRouter's models list on 2026-11-24. The free routes of the same models cost nothing and are rate-limited.

#### [day1#check-settings] Which setting fits field extraction?

*Checkpoint*

**Question:** The kiosk desk will read a licence number and an expiry date out of each owner's message, and a program will store them. Which setting do you choose?

- A. Temperature 1.0 so the model explores phrasings
- B. Temperature 0.7 with max_tokens 5 to keep it brief
- C. Temperature 0, a limit with room for the whole object, a check on the stop signal
- D. High reasoning effort, since dates are hard

#### [day1#lab-1-2] Settings that change the answer

Lab 1.2 · 30 min

Send the same desk question under different settings, count distinct answers, catch a reply cut by the token limit, read what reasoning effort adds in tokens, and write a settings table for four kinds of task.

[D1_2_settings.ipynb](https://sdaiaacademy.github.io/dev-llm-201/labs/D1_2_settings.ipynb)

- [ ] Five samples at two temperatures (7 min)
- [ ] A reply cut by the token limit (6 min)
- [ ] Reasoning effort and what it costs (7 min)
- [ ] A settings table for four kinds of task (6 min)
- [ ] Tokens and cost per setting (4 min)
- [ ] ✱ Stretch: Fix a seed and see what it does and does not promise

### Session 3: Streaming, retries and rate limits

#### [day1#s3] Streaming, retries and rate limits

*Session 3*

- Measure time to first token on a streamed reply
- Retry with backoff and honour Retry-After
- Stay under a provider's rate limit with a client-side limiter

#### [day1#time-to-first-token] Streaming shows the first words while the rest is still being written

*What the user feels*

```python
# file: python
t0 = time.perf_counter()
for piece in G.stream(messages):
    if first is None:
        first = time.perf_counter() - t0
    show(piece)
```

- **Time to first token** is what a person feels as speed
- Total time still matters for cost and for a program waiting on the whole reply
- Leaving the loop early closes the stream
- Never parse JSON before the stream has ended

#### [day1#retry-or-not] Retry what may pass later; fix what will fail again

*Errors are not all alike*

| Status | Meaning | Retry? |
| --- | --- | --- |
| 429 | Rate limited | Yes, after `Retry-After` |
| 500, 502, 503, 504, a timeout | The server or the network failed | Yes, with backoff |
| 400, 422 | The request is wrong | No: fix the body |
| 401, 403 | The key is wrong or not allowed | No: fix the key |
| 404 | No such model or path | No: fix the alias file |

#### [day1#backoff-jitter] Wait longer after each failure, add jitter, and obey Retry-After

*How long to wait*

1. **Attempt 1** fails: wait 0.1 s + jitter
2. **Attempt 2** fails: wait 0.2 s + jitter
3. **Attempt 3** 429 with Retry-After: wait what the server says
4. **Give up** after the last retry: raise

> **Why jitter.** When a hundred clients fail together and retry on the same schedule, they fail together again. A random part spreads them out.

#### [day1#free-route-limits] Free models allow 20 requests a minute and 50 a day

*The free route's limits*

- **20** requests a minute
- **50** requests a day, under 10 credits bought
- **1,000** requests a day once 10 credits were bought

Plan the labs around them: quick mode, the response cache, and a limiter in the client.

#### [day1#client-limiter] A limiter in the client keeps the last minute under the quota

*Wait before you are refused*

```python
# file: the idea
sent = [t for t in sent if now - t < 60]
if len(sent) >= 20:
    sleep(60 - (now - sent[0]))
sent.append(now)
```

- **Test it with a fake clock.** Pass the clock and the sleep in, and a simulated minute takes no time at all.
- **One limiter per quota.** Two notebooks on one key share one quota: the provider counts the key, not the notebook.

#### [day1#fallback-order] After its retries, try the next alias in a fixed order

*When one model stays down*

- The fallback list lives in the alias file, not in code
- Log which alias answered: a quality drop may be a silent fallback
- A fallback model must pass the same evaluation as the first

- **What goes wrong.** A fallback to a model nobody measured: the desk keeps answering, but worse, and nobody knows why.

#### [day1#check-retries] What should the client do with this error?

*Checkpoint*

**Question:** A call to the free route answers 429 with the header `Retry-After: 4`. The client has retries left. What does it do?

- A. Raise at once and show the applicant an error
- B. Wait four seconds, then send the same request again
- C. Retry immediately, three times in a row
- D. Shorten the prompt and send it again at once

#### [day1#lab-1-3] Streaming, retries and rate limits

Lab 1.3 · 35 min

Stream a reply and time its first token, sort ten provider errors into retry or not, write a retry with backoff, jitter and Retry-After against a flaky test server, add a limiter of 20 requests a minute and a fallback model.

[D1_3_resilient_client.ipynb](https://sdaiaacademy.github.io/dev-llm-201/labs/D1_3_resilient_client.ipynb)

- [ ] Stream a reply and time the first token (7 min)
- [ ] Sort ten errors: retry or not (6 min)
- [ ] Retry with backoff, jitter and Retry-After (9 min)
- [ ] A client-side limit of 20 requests a minute (7 min)
- [ ] Fall back after the retries run out (6 min)
- [ ] ✱ Stretch: Stop a stream when the user leaves

### Session 4: Templates, versions and diffs

#### [day1#s4] Templates, versions and diffs

*Session 4*

- Keep a prompt as a versioned template file
- Log a pass rate for each version on fixed test inputs
- Change one version and read the diff against the log

#### [day1#prompt-is-code] A prompt is code: a file, a version, a review

*Where prompts live*

- **A file.** One template per task in `prompts/`, next to the code that uses it.
- **A version.** The header says which version; the run log records it with every result.
- **A review.** A change arrives as a diff with two log lines: before and after.

> **What goes wrong.** A prompt edited in a notebook cell or a dashboard, with no version: nobody can say which wording produced last week's answers.

#### [day1#template-anatomy] Instructions in the system part; the applicant's text only in the user part

*A parallel example*

```markdown
<!-- file: prompts/kiosk_reminder.md -->
---
name: kiosk_reminder
version: 3
---
[system]
Write a renewal reminder for a market kiosk.
Say that you are an AI assistant.
[user]
Licence record: {input}
```

- The header holds the name and the version
- `{input}` appears once, in the user part
- Rules are sentences a reviewer can check

#### [day1#checks-before-edits] Fix the test inputs and the checks first, then edit the prompt

*Before changing a word*

| Kiosk desk task | A pass means, checked by code |
| --- | --- |
| Read the licence number | Exactly the number, in its standard form, or NONE |
| Classify a message | One label from the fixed list, nothing else |
| Draft a reminder | Says it is an AI assistant, in the owner's language, under 80 words |

Inputs and checks stay fixed across versions, so a change in the pass rate comes from the prompt.

#### [day1#run-log-line] Every run writes one log line: versions, model, passes

*The evidence*

```json
// file: run_log.jsonl (kiosk desk, illustrative)
{"label": "v3", "versions": {"kiosk_reminder": 3, "licence_no": 2},
 "alias": "gemma-31b", "provider": "openrouter",
 "passes": {"kiosk_reminder": 4, "licence_no": 5}, "pass_rate": 0.9}
```

- **Versions.** Which wording produced it.
- **Alias and provider.** Which model; stand-in runs say so.
- **Passes per task.** Where the change helped or hurt.

#### [day1#diff-and-noise] Read the diff, then rerun before you believe a small gain

*Reading a change*

```diff
// file: diff
 [system]
-Write a renewal reminder for a market kiosk.
+Write a renewal reminder for a market kiosk.
+Reply in the owner's language.
```

- **One rule per change.** Then the log says which rule helped.
- **Noise.** On a real model one input of twenty can flip between runs. Rerun both versions before you claim it.

#### [day1#check-versions] Did version 2 help?

*Checkpoint*

**Question:** Version 1 passed 16 of 20 inputs. Overnight someone changed two rules and three test inputs, and version 2 passed 18. What can you conclude?

- A. Version 2 is better by ten points
- B. Version 2 is worse, since two rules changed at once
- C. The two rules explain exactly two of the new passes
- D. Nothing yet: rerun both versions on the same fixed inputs

#### [day1#lab-1-4] Raise a versioned prompt's pass rate

Lab 1.4 · 35 min

Run four prompt templates for the desk's tasks on 20 test inputs with code checks, log the pass rate of version 1, read the failures, write version 2 with a diff and log it again.

[D1_4_versioned_prompts.ipynb](https://sdaiaacademy.github.io/dev-llm-201/labs/D1_4_versioned_prompts.ipynb)

- [ ] Four templates as files with a version (6 min)
- [ ] Run version 1 on 20 inputs and log it (7 min)
- [ ] Read the failures (7 min)
- [ ] Version 2 and its diff (9 min)
- [ ] Rerun and compare the two log lines (6 min)
- [ ] ✱ Stretch: Record each template's hash in the log line

#### [day1#wrap-up] Name aliases, read stop signals, keep prompts as versioned files

*Day 1 · three things to keep*

- **Aliases.** Code names an alias; a file maps it to a model. Swapping is an edit, not a rewrite.
- **Signals.** Read why a reply stopped and which errors may pass later. Retry those only.
- **Prompts as code.** A file, a version, fixed inputs, a log line per run.

#### [day1#next] Tomorrow: untrusted text, validated outputs and tools that write

*Before Day 2*

- Guided study (60 minutes): read handbook sections PH-09 to PH-11 and PH-15, and finish any Day 1 lab
- Bring your run log from Lab 1.4
- Think of one message a citizen could send that would trick an assistant into doing something

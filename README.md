<!-- academy:title -->
# Building Applications on Language Models

بناء التطبيقات على النماذج اللغوية

AI Engineering Track · SDAIA Academy · DEV-LLM-201 · Level 200

Build a bilingual help-desk assistant from the API up: provider-neutral calls, versioned prompts, validated outputs, confirmed tool calls and cited answers, measured before a model is chosen

Participants build a language model application from the API up: provider-neutral calls, prompts kept as versioned code, structured outputs that validate, tool calling with confirmation before side effects, and answers grounded in documents with citations, all measured on a first evaluation set. One synthetic case study, a bilingual permits help desk with a policy handbook and a case database, runs through all four days.

**Format:** Intensive: 4 teaching days and a capstone day, with guided pre-work and a tracked follow-up task

**Course page:** https://sdaiaacademy.github.io/dev-llm-201/
<!-- /academy:title -->

## Outcomes

| | Outcomes | Level | Evidence |
|---|---|---|---|
| LO1 | Distinguish the chat-message, item-list and provider-neutral response shapes of model APIs, given three raw request and response pairs | Awareness | pairs annotated field by field, checked against a reference |
| LO2 | Implement prompts as versioned templates that keep instructions apart from untrusted user text, given four tasks and 20 test inputs | Applied | a run log of pass rates across two revisions |
| LO3 | Implement structured outputs that validate against a schema, with a bounded retry and a fallback, given 50 labelled synthetic citizen requests | Applied | schema-valid rate and field accuracy |
| LO4 | Configure tool calling with typed tools, recovery from tool errors and confirmation before state changes, given three tools over a synthetic case database | Applied | passing integration tests and ten saved traces |
| LO5 | Measure quality, latency and cost per request for three candidate models, given the evaluation set and one gateway | Applied | a results table and a justified model choice |
| LO6 | Build a grounded answering feature that cites sources and declines when the documents hold no answer, given a synthetic handbook and 30 questions, some unanswerable | Performance | correctness, citation accuracy and refusal rate from two runs, defended live |

<!-- academy:units -->
## Units

| Unit | Title | Sessions | Slides |
|---|---|---|---|
| Day 1 | Calling models without lock-in | Three API shapes and gateways; Sampling, reasoning effort and token limits; Streaming, retries and rate limits; Templates, versions and diffs | [`slides/day1.html`](slides/day1.html) |
| Day 2 | Untrusted text, schemas and tools | User and retrieved text as untrusted data; Constrained decoding versus validate and retry; Tool schemas and tool errors; Confirmation before side effects | [`slides/day2.html`](slides/day2.html) |
| Day 3 | Workflows and grounded answers | Fixed workflows before agents; Prompt versus retrieval on demand; Keyword and embedding search over a small corpus; Citations and saying no answer exists | [`slides/day3.html`](slides/day3.html) |
| Day 4 | Measuring and choosing | Error analysis on the first traces; A small evaluation set from real tasks; Code checks and one model-graded check; Open-weight versus hosted models and licences | [`slides/day4.html`](slides/day4.html) |
| Capstone | Capstone: a grounded help-desk assistant and its defence |  | [`slides/capstone.html`](slides/capstone.html) |
<!-- /academy:units -->

## Case study

**Al-Qatad City Municipality, Public Space Permits Help Desk** (fictional). Participants build **Rafeef** (رفيف), the desk's bilingual assistant, over a synthetic policy handbook of 18 sections in English and Arabic, a case database of 160 permit cases, 50 labelled citizen requests, 30 grounding questions (8 unanswerable), 60 pilot traces and 30 officer labels. All data is synthetic and committed in `labs/data/`; the municipality, its people and every record are invented. The capstone moves Rafeef to another desk of the same municipality, Parks and Facilities Bookings (`labs/capstone/`).

Every lab runs on free hosted models through one small gateway (`labs/gateway.py`, aliases in `labs/gateway.toml`). Without a key, or with `DESK_PROVIDER=standin`, a scripted stand-in answers instead: same code, rule-based answers, and numbers that are scripted, not measured. Details in [`labs/README.md`](labs/README.md).

<!-- academy:labs -->
## Labs

Every lab is a notebook in `labs/`. Open it in Google Colab from the course page, or run it locally with `uv`. Exercises raise `NotImplementedError` until they are done; the reference versions are in `labs/solutions/`.

| | Session | Lab | File |
|---|---|---|---|
| 1.1 | Day 1 · Session 1 | One gateway, three models | [`D1_1_one_gateway.ipynb`](labs/D1_1_one_gateway.ipynb) |
| 1.2 | Day 1 · Session 2 | Settings that change the answer | [`D1_2_settings.ipynb`](labs/D1_2_settings.ipynb) |
| 1.3 | Day 1 · Session 3 | Streaming, retries and rate limits | [`D1_3_resilient_client.ipynb`](labs/D1_3_resilient_client.ipynb) |
| 1.4 | Day 1 · Session 4 | Raise a versioned prompt's pass rate | [`D1_4_versioned_prompts.ipynb`](labs/D1_4_versioned_prompts.ipynb) |
| 2.1 | Day 2 · Session 1 | Untrusted text stays data | [`D2_1_untrusted_text.ipynb`](labs/D2_1_untrusted_text.ipynb) |
| 2.2 | Day 2 · Session 2 | Extract validated fields from 50 requests | [`D2_2_validated_fields.ipynb`](labs/D2_2_validated_fields.ipynb) |
| 2.3 | Day 2 · Session 3 | Typed tools and tool errors | [`D2_3_typed_tools.ipynb`](labs/D2_3_typed_tools.ipynb) |
| 2.4 | Day 2 · Session 4 | Three tools with a confirmation step | [`D2_4_confirmed_tools.ipynb`](labs/D2_4_confirmed_tools.ipynb) |
| 3.1 | Day 3 · Session 1 | A fixed workflow before an agent | [`D3_1_workflow_first.ipynb`](labs/D3_1_workflow_first.ipynb) |
| 3.2 | Day 3 · Session 2 | Whole handbook or retrieved sections | [`D3_2_prompt_or_retrieval.ipynb`](labs/D3_2_prompt_or_retrieval.ipynb) |
| 3.3 | Day 3 · Session 3 | Keyword and embedding search | [`D3_3_search.ipynb`](labs/D3_3_search.ipynb) |
| 3.4 | Day 3 · Session 4 | Ground and score answers on 30 questions | [`D3_4_grounded_answers.ipynb`](labs/D3_4_grounded_answers.ipynb) |
| 4.1 | Day 4 · Session 1 | Error analysis on the first traces | [`D4_1_error_analysis.ipynb`](labs/D4_1_error_analysis.ipynb) |
| 4.2 | Day 4 · Session 2 | A small evaluation set from real tasks | [`D4_2_eval_set.ipynb`](labs/D4_2_eval_set.ipynb) |
| 4.3 | Day 4 · Session 3 | Code checks and one grader | [`D4_3_checks_and_grader.ipynb`](labs/D4_3_checks_and_grader.ipynb) |
| 4.4 | Day 4 · Session 4 | Choose among three models | [`D4_4_model_choice.ipynb`](labs/D4_4_model_choice.ipynb) |
<!-- /academy:labs -->

## Capstone

A grounded bilingual help-desk assistant, submitted as a repository whose README reports a 30-case evaluation from two runs and a model choice, with a ten-minute defence

**Submission:** Individual. A public GitHub repository link: Rafeef rebuilt for the Parks and Facilities Bookings handbook (`labs/capstone/`), whose README reports the 30-case evaluation from two runs, the model choice with quality, latency and cost, and the data classification, with the run logs and the commit history kept. Then a ten-minute defence: six minutes of talk, then four of questions in which the assessor swaps the model alias and the participant reruns the evaluation and explains what changed.

| Criterion | Weight |
|---|---|
| Grounded answering on the 30 cases from two runs: correctness, citation accuracy and refusals | 30 |
| Structured outputs and tools: schemas that validate, tool errors handled, confirmation before a booking | 20 |
| Prompts as versioned code, with untrusted text kept apart from instructions | 15 |
| Model choice from measured quality, latency and cost through one gateway | 20 |
| Repository and responsible use: reproducible runs, data classification, AI disclosure | 15 |

## Assessment

- Supervised check without AI assistance (15%)
- Graded labs (35%)
- Capstone on a five-criterion rubric (40%)
- Live defence (10%)

Passing: 70% overall, 60% on the capstone and a pass on the supervised check.

Authenticity: Commit history and run logs; in the defence the assessor swaps the model and the participant reruns and explains the evaluation.

Certificate: completion with assessed work.

The graded labs are the five lab lines of the catalog entry, 7% each: 1.1 (LO1), 1.4 (LO2), 2.2 (LO3), 2.4 (LO4) and 3.4 (LO6). LO5 is assessed by the capstone's model choice criterion. The supervised check has two parts of 60 minutes on the capstone day: part A written, part B at the keyboard, both without AI. The live defence is scored on its own criteria (the explanation of the work, and the rerun after the model swap), so nothing is counted twice.

## AI policy

AI-off for the first raw API call and the supervised check. AI-tutor in the labs. AI-full in the capstone, which the participant defends live.

## Responsible use

Covers data classification before data reaches a hosted model, untrusted input and disclosure that users are talking to an AI system. In the first lab participants classify the synthetic data and record which endpoint may receive it.

Under SDAIA's generative AI guidelines for government (section 3.5), data classified Restricted or higher is not entered into generative AI tools, which are limited to data classified Public. The three endpoints the labs use (a hosted free model, a model hosted by the entity, none) are the case organisation's own rule for the exercise. Its route for Restricted data to a model the entity hosts goes beyond the guideline, which makes no exception for an entity's own model: the case assumes that the municipality's data management office approved that route after a risk assessment, and the labs say so.

## Hours

| Part | Minutes | Where |
|---|---|---|
| Instruction | 420 | 16 sessions of 60 minutes, less their labs: concepts and a checkpoint in each |
| Labs | 540 | 16 labs, 135 minutes a day (35 + 30 + 35 + 35 on Day 1; 30 + 35 + 35 + 35 on Day 2; 35 + 30 + 35 + 35 on Day 3; 35 + 35 + 30 + 35 on Day 4) |
| Guided self-study | 600 | pre-work and setup 120; after Days 1, 2 and 3: 60 each; capstone plan after Day 4: 60; tracked follow-up task: 240 |
| Assessment | 120 | the supervised check, two parts of 60 minutes |
| Capstone | 480 | tracked build between Day 4 and the capstone day 180; capstone day 300: opening and rubric 15, final preparation 45, 16 defences of 10 minutes with 2 between them 192, trainer review 28, follow-up task brief 20 |
| Total | 2,160 | 36 hours: instruction 7, lab 9, guided self-study 10, assessment 2, capstone 8 |

## Repository

| Folder | Contents |
|---|---|
| `slides/` | The four day decks and the capstone deck, with checkpoints and speaker notes |
| `labs/` | The notebooks, their sources in `labs/_src/`, solutions, data generator, gateway, stand-in and helpers |
| `labs/capstone/` | The capstone pack: bookings handbook, database, requests, the 30 evaluation cases |
| `assessments/bank.json` | Practice questions, several per outcome |

Build the site with `node academy.mjs build`; check it with `node academy.mjs check`.

## Prerequisites

- Writes and tests Python that calls an HTTP API
- Explains tokens, context windows and sampling at the depth of FND-AIC-102

<!-- academy:tools -->
## Tools

Each line is a capability; the examples are interchangeable.

- **Language model access through a provider-neutral endpoint:** a locally served open-weight model, a hosted open-weight model on a free tier, any commercial API
- **Provider-neutral model gateway:** LiteLLM, agentgateway
- **Schema validation and constrained output:** Pydantic, Instructor, Outlines
- **Search over a small corpus:** SQLite full-text search, Sentence Transformers with FAISS
- **Evaluation and tracing:** promptfoo, Inspect, Langfuse
<!-- /academy:tools -->

<!-- academy:sources -->
## Sources

### Model APIs and gateways

- [Open Responses: specification](https://www.openresponses.org/specification)
- [OpenRouter: API rate limits](https://openrouter.ai/docs/api/reference/limits)
- [OpenRouter: models list with prices (read on 2026-11-24)](https://openrouter.ai/api/v1/models)
- [OpenRouter: embedding models list (read on 2026-11-24)](https://openrouter.ai/api/v1/embeddings/models)

### Models and licences

- [Hugging Face: google/gemma-4-31B-it model card metadata](https://huggingface.co/api/models/google/gemma-4-31B-it)
- [Gemma 4 licence (Apache License 2.0)](https://gemma.ai/resources/apache-2/)
- [Hugging Face: NVIDIA Nemotron 3 Ultra model card metadata](https://huggingface.co/api/models/nvidia/NVIDIA-Nemotron-3-Ultra-550B-A55B-BF16)
- [OpenMDW License 1.1](https://openmdw.ai/license/1-1/)

### Search

- [SQLite FTS5 extension](https://www.sqlite.org/fts5.html)

### National references

- [مبادئ الذكاء الاصطناعي التوليدي للجهات الحكومية (سدايا، مايو 2025)](https://sdaia.gov.sa/ar/SDAIA/about/Files/GenAIGuidelinesForGovernmentARCompressed.pdf)
- [Generative Artificial Intelligence Guidelines for Government (SDAIA, May 2025)](https://sdaia.gov.sa/en/SDAIA/about/Files/GenAIGuidelinesForGovernmentENCompressed.pdf)
- [Data Classification Policy (National Data Management Office)](https://sdaia.gov.sa/en/SDAIA/about/Documents/DataClassificationPolicy.pdf)
- [سياسة تصنيف البيانات (مكتب إدارة البيانات الوطنية)](https://sdaia.gov.sa/ar/SDAIA/about/Documents/DataClassificationPolicyAr.pdf)
- [Personal Data Protection Law](https://sdaia.gov.sa/en/SDAIA/about/Documents/PersonalDataProtectionLaw.pdf)
- [نظام حماية البيانات الشخصية](https://sdaia.gov.sa/ar/SDAIA/about/Documents/PersonalDataProtectionLawAr.pdf)
- [AI Ethics Principles (SDAIA)](https://sdaia.gov.sa/en/SDAIA/about/Documents/ai-principles.pdf)
<!-- /academy:sources -->


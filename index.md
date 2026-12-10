---
course: "Building Applications on Language Models"
code: "DEV-LLM-201"
version: "2027.1.0"
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/dev-llm-201/index.html"
---

# Building Applications on Language Models

بناء التطبيقات على النماذج اللغوية

AI Engineering Track · 4 teaching days + capstone day · 36 hours · Level 200

Build a bilingual help-desk assistant from the API up: provider-neutral calls, versioned prompts, validated outputs, confirmed tool calls and cited answers, measured before a model is chosen

Participants build a language model application from the API up: provider-neutral calls, prompts kept as versioned code, structured outputs that validate, tool calling with confirmation before side effects, and answers grounded in documents with citations, all measured on a first evaluation set. One synthetic case study, a bilingual permits help desk with a policy handbook and a case database, runs through all four days.

**Who it is for:** Practitioners. Software engineers, data engineers and data scientists who put language, document and voice features into products and services.

**Format:** Intensive: 4 teaching days and a capstone day, with guided pre-work and a tracked follow-up task

## The case study

**Al-Qatad City Municipality, Public Space Permits Help Desk.** The help desk of a fictional city's municipality answers questions about food-truck, street-filming, temporary-tent and community-event permits in Arabic and English. Participants build Rafeef, its assistant: calls through one gateway, prompts as versioned files, validated fields from 50 citizen requests, three typed tools over the case database with a confirmation before an inspection is booked, answers grounded in the 18-section policy handbook with citations and refusals, then error analysis, a first evaluation set and a choice among three models. All data is synthetic and generated with a fixed seed.

## The course

### Day 1: Calling models without lock-in

Slides: https://sdaiaacademy.github.io/dev-llm-201/slides/day1.md

- **Session 1: Three API shapes and gateways**
  - Classify the case data and name the endpoint each file may reach
  - Make a raw model call without an SDK
  - Read the chat-message, item-list and Open Responses shapes field by field
  - [Lab 1.1: One gateway, three models (35 min)](https://sdaiaacademy.github.io/dev-llm-201/labs/D1_1_one_gateway.ipynb)
- **Session 2: Sampling, reasoning effort and token limits**
  - Predict how temperature changes repeated answers
  - Detect a reply cut by the token limit
  - Price a setting in tokens before choosing it
  - [Lab 1.2: Settings that change the answer (30 min)](https://sdaiaacademy.github.io/dev-llm-201/labs/D1_2_settings.ipynb)
- **Session 3: Streaming, retries and rate limits**
  - Measure time to first token on a streamed reply
  - Retry with backoff and honour Retry-After
  - Stay under a provider's rate limit with a client-side limiter
  - [Lab 1.3: Streaming, retries and rate limits (35 min)](https://sdaiaacademy.github.io/dev-llm-201/labs/D1_3_resilient_client.ipynb)
- **Session 4: Templates, versions and diffs**
  - Keep a prompt as a versioned template file
  - Log a pass rate for each version on fixed test inputs
  - Change one version and read the diff against the log
  - [Lab 1.4: Raise a versioned prompt's pass rate (35 min)](https://sdaiaacademy.github.io/dev-llm-201/labs/D1_4_versioned_prompts.ipynb)

### Day 2: Untrusted text, schemas and tools

Slides: https://sdaiaacademy.github.io/dev-llm-201/slides/day2.md

- **Session 1: User and retrieved text as untrusted data**
  - Recognise an instruction hidden in data
  - Fence untrusted text in a template and say so in the instructions
  - Disclose in the first reply that the user is talking to an AI system
  - [Lab 2.1: Untrusted text stays data (30 min)](https://sdaiaacademy.github.io/dev-llm-201/labs/D2_1_untrusted_text.ipynb)
- **Session 2: Constrained decoding versus validate and retry**
  - Write a schema whose constraints catch wrong values
  - Compare constrained decoding with validate and retry
  - Bound the retries and fall back to an officers' queue
  - [Lab 2.2: Extract validated fields from 50 requests (35 min)](https://sdaiaacademy.github.io/dev-llm-201/labs/D2_2_validated_fields.ipynb)
- **Session 3: Tool schemas and tool errors**
  - Describe a tool call as a request the application runs
  - Write a typed argument schema for a case tool
  - Return errors a model can act on
  - [Lab 2.3: Typed tools and tool errors (35 min)](https://sdaiaacademy.github.io/dev-llm-201/labs/D2_3_typed_tools.ipynb)
- **Session 4: Confirmation before side effects**
  - Separate tools that read from tools that change state
  - Require a confirmation token before a write
  - Prove the behaviour with integration tests and saved traces
  - [Lab 2.4: Three tools with a confirmation step (35 min)](https://sdaiaacademy.github.io/dev-llm-201/labs/D2_4_confirmed_tools.ipynb)

### Day 3: Workflows and grounded answers

Slides: https://sdaiaacademy.github.io/dev-llm-201/slides/day3.md

- **Session 1: Fixed workflows before agents**
  - Draw a request's path before giving a model the choice
  - Build a fixed workflow of route, extract, look up and reply
  - Compare it with a tool loop on correctness, calls and variance
  - [Lab 3.1: A fixed workflow before an agent (35 min)](https://sdaiaacademy.github.io/dev-llm-201/labs/D3_1_workflow_first.ipynb)
- **Session 2: Prompt versus retrieval on demand**
  - Count what the whole handbook costs in every call
  - Fetch only the sections a question needs
  - Choose between the two for a stated volume and budget
  - [Lab 3.2: Whole handbook or retrieved sections (30 min)](https://sdaiaacademy.github.io/dev-llm-201/labs/D3_2_prompt_or_retrieval.ipynb)
- **Session 3: Keyword and embedding search over a small corpus**
  - Normalise Arabic text before keyword search
  - Build keyword and embedding search over the handbook
  - Score search on hit at 1 and recall at 3
  - [Lab 3.3: Keyword and embedding search (35 min)](https://sdaiaacademy.github.io/dev-llm-201/labs/D3_3_search.ipynb)
- **Session 4: Citations and saying no answer exists**
  - Write a grounded prompt that cites section ids
  - Decline when the retrieved sections hold no answer
  - Score correctness, citation accuracy and refusals by code
  - [Lab 3.4: Ground and score answers on 30 questions (35 min)](https://sdaiaacademy.github.io/dev-llm-201/labs/D3_4_grounded_answers.ipynb)

### Day 4: Measuring and choosing

Slides: https://sdaiaacademy.github.io/dev-llm-201/slides/day4.md

- **Session 1: Error analysis on the first traces**
  - Write open notes on real traces before choosing metrics
  - Group notes into failure types and count them
  - Pick the fix with the largest share of failures
  - [Lab 4.1: Error analysis on the first traces (35 min)](https://sdaiaacademy.github.io/dev-llm-201/labs/D4_1_error_analysis.ipynb)
- **Session 2: A small evaluation set from real tasks**
  - Sample evaluation cases from real requests by kind
  - Write an expected result a check can test
  - Version and freeze the set before comparing anything
  - [Lab 4.2: A small evaluation set from real tasks (35 min)](https://sdaiaacademy.github.io/dev-llm-201/labs/D4_2_eval_set.ipynb)
- **Session 3: Code checks and one model-graded check**
  - Write code checks for schema, citation and refusal
  - Write one model grader for faithfulness
  - Measure the grader's agreement with officer labels
  - [Lab 4.3: Code checks and one grader (30 min)](https://sdaiaacademy.github.io/dev-llm-201/labs/D4_3_checks_and_grader.ipynb)
- **Session 4: Open-weight versus hosted models and licences**
  - Run one evaluation set on three models through one gateway
  - Report quality, latency and cost per request
  - Read a model licence and a hosting term before choosing
  - [Lab 4.4: Choose among three models (35 min)](https://sdaiaacademy.github.io/dev-llm-201/labs/D4_4_model_choice.ipynb)

### Capstone: Capstone: a grounded help-desk assistant and its defence

Slides: https://sdaiaacademy.github.io/dev-llm-201/slides/capstone.md

## Capstone

A grounded bilingual help-desk assistant, submitted as a repository whose README reports a 30-case evaluation from two runs and a model choice, with a ten-minute defence

**What you submit:** Individual. A public GitHub repository link: Rafeef rebuilt for the municipality's Parks and Facilities Bookings handbook (labs/capstone/), whose README reports the 30-case evaluation from two runs, the model choice with quality, latency and cost, and the data classification, with the run logs and the commit history kept. Then a ten-minute defence: six minutes of talk, then four of questions in which the assessor swaps the model alias and the participant reruns the evaluation and explains what changed.

**Rubric:**

- Grounded answering on the 30 cases from two runs: correctness, citation accuracy and refusals: 30%
- Structured outputs and tools: schemas that validate, tool errors handled, confirmation before a booking: 20%
- Prompts as versioned code, with untrusted text kept apart from instructions: 15%
- Model choice from measured quality, latency and cost through one gateway: 20%
- Repository and responsible use: reproducible runs, data classification, AI disclosure: 15%

## Outcomes

- **LO1** Distinguish the chat-message, item-list and provider-neutral response shapes of model APIs, given three raw request and response pairs (Awareness) Evidence: pairs annotated field by field, checked against a reference
- **LO2** Implement prompts as versioned templates that keep instructions apart from untrusted user text, given four tasks and 20 test inputs (Applied) Evidence: a run log of pass rates across two revisions
- **LO3** Implement structured outputs that validate against a schema, with a bounded retry and a fallback, given 50 labelled synthetic citizen requests (Applied) Evidence: schema-valid rate and field accuracy
- **LO4** Configure tool calling with typed tools, recovery from tool errors and confirmation before state changes, given three tools over a synthetic case database (Applied) Evidence: passing integration tests and ten saved traces
- **LO5** Measure quality, latency and cost per request for three candidate models, given the evaluation set and one gateway (Applied) Evidence: a results table and a justified model choice
- **LO6** Build a grounded answering feature that cites sources and declines when the documents hold no answer, given a synthetic handbook and 30 questions, some unanswerable (Performance) Evidence: correctness, citation accuracy and refusal rate from two runs, defended live

## Tools

- **Language model access through a provider-neutral endpoint:** a locally served open-weight model, a hosted open-weight model on a free tier, any commercial API
- **Provider-neutral model gateway:** LiteLLM, agentgateway
- **Schema validation and constrained output:** Pydantic, Instructor, Outlines
- **Search over a small corpus:** SQLite full-text search, Sentence Transformers with FAISS
- **Evaluation and tracing:** promptfoo, Inspect, Langfuse

## Prerequisites

- Writes and tests Python that calls an HTTP API
- Explains tokens, context windows and sampling at the depth of FND-AIC-102
- Setup: a laptop CPU with uv, or Google Colab, and a free OpenRouter key. Nothing downloads a model. Without a key the labs run on a scripted stand-in model. Run 00_setup_check before Day 1; see labs/README.md.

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

---

SDAIA Academy · AI Engineering Track · Building Applications on Language Models

Course version 2027.1.0 · engine 1.0.0 · built 2026-12-09 · commit c8c2624

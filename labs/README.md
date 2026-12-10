# Building Applications on Language Models: labs

Hands-on notebooks for the SDAIA Academy course **DEV-LLM-201 Building Applications on Language Models (بناء التطبيقات على النماذج اللغوية)**. Every lab builds a piece of **Rafeef (رفيف)**, the bilingual assistant of the **Public Space Permits Help Desk of Al-Qatad City Municipality**, a fictional municipality. Each lab starts from supplied files, so none depends on another.

All labs call **free hosted models over an API** through one small gateway. Nothing runs a model on your machine; a laptop processor or a Colab CPU runtime is enough.

## Quick start

**1 · A free key (optional).** Create an OpenRouter key at <https://openrouter.ai/keys>. Free models (ids ending in `:free`) allow 20 requests a minute and 50 a day; once 10 credits have been bought the daily limit is 1,000 ([limits](https://openrouter.ai/docs/api/reference/limits)). Quick mode (`DESK_QUICK=1`) and the response cache (`labs/cache/`) keep a participant inside the free tier.

**Without a key**, or with `DESK_PROVIDER=standin`, every call goes to `standin.py`, a **scripted stand-in**: rule-based answers in the same response shape, the same on every run. It is not a language model, and every number it gives (accuracy, tokens, latency) is scripted. Use it to learn the code; use a real model to learn what models do.

**2a · Google Colab.** Open a notebook from the [course page](https://sdaiaacademy.github.io/dev-llm-201/), or `https://colab.research.google.com/github/SDAIAAcademy/dev-llm-201/blob/main/labs/<notebook>.ipynb`. Add `OPENROUTER_API_KEY` in the Secrets panel and allow notebook access. The first cell clones the repository and installs `requirements-colab.txt`.

**2b · Local.**

```bash
git clone https://github.com/SDAIAAcademy/dev-llm-201
cd dev-llm-201/labs
cp .env.example .env      # paste your key after OPENROUTER_API_KEY=
uv sync                   # pyproject.toml and uv.lock pin every version
uv run jupyter lab
```

Run `00_setup_check.ipynb` once before Day 1. On Windows, if an import fails with "The filename or extension is too long", set `UV_PROJECT_ENVIRONMENT` to a short folder of your own before `uv sync`.

## Settings (`labs/.env`)

| Setting | Default | What it does |
|---|---|---|
| `OPENROUTER_API_KEY` | empty | The key; empty means the stand-in answers |
| `DESK_PROVIDER` | empty | `standin` forces the stand-in even with a key |
| `DESK_QUICK` | `0` | `1` runs fewer samples and requests |
| `DESK_CACHE` | `1` | `0` sends every request again instead of replaying `labs/cache/` |

Models are named by alias in `gateway.toml`: `gemma-31b` (default, `google/gemma-4-31b-it:free`), `gemma-26b-a4b` (`google/gemma-4-26b-a4b-it:free`) and `nemotron-ultra` (`nvidia/nemotron-3-ultra-550b-a55b:free`), with `nvidia/nemotron-3.5-embed-1b:free` for embeddings. All four were listed as free on 2026-11-24. Free routes change: check <https://openrouter.ai/models> the week before the course and edit `gateway.toml` only.

## Notebooks

| Day | Lab | Notebook |
|---|---|---|
| 0 | Setup check | [`00_setup_check.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/dev-llm-201/blob/main/labs/00_setup_check.ipynb) |
| 1 | 1.1 One gateway, three models | [`D1_1_one_gateway.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/dev-llm-201/blob/main/labs/D1_1_one_gateway.ipynb) |
| 1 | 1.2 Settings that change the answer | [`D1_2_settings.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/dev-llm-201/blob/main/labs/D1_2_settings.ipynb) |
| 1 | 1.3 Streaming, retries and rate limits | [`D1_3_resilient_client.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/dev-llm-201/blob/main/labs/D1_3_resilient_client.ipynb) |
| 1 | 1.4 Raise a versioned prompt's pass rate | [`D1_4_versioned_prompts.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/dev-llm-201/blob/main/labs/D1_4_versioned_prompts.ipynb) |
| 2 | 2.1 Untrusted text stays data | [`D2_1_untrusted_text.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/dev-llm-201/blob/main/labs/D2_1_untrusted_text.ipynb) |
| 2 | 2.2 Extract validated fields from 50 requests | [`D2_2_validated_fields.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/dev-llm-201/blob/main/labs/D2_2_validated_fields.ipynb) |
| 2 | 2.3 Typed tools and tool errors | [`D2_3_typed_tools.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/dev-llm-201/blob/main/labs/D2_3_typed_tools.ipynb) |
| 2 | 2.4 Three tools with a confirmation step | [`D2_4_confirmed_tools.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/dev-llm-201/blob/main/labs/D2_4_confirmed_tools.ipynb) |
| 3 | 3.1 A fixed workflow before an agent | [`D3_1_workflow_first.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/dev-llm-201/blob/main/labs/D3_1_workflow_first.ipynb) |
| 3 | 3.2 Whole handbook or retrieved sections | [`D3_2_prompt_or_retrieval.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/dev-llm-201/blob/main/labs/D3_2_prompt_or_retrieval.ipynb) |
| 3 | 3.3 Keyword and embedding search | [`D3_3_search.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/dev-llm-201/blob/main/labs/D3_3_search.ipynb) |
| 3 | 3.4 Ground and score answers on 30 questions | [`D3_4_grounded_answers.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/dev-llm-201/blob/main/labs/D3_4_grounded_answers.ipynb) |
| 4 | 4.1 Error analysis on the first traces | [`D4_1_error_analysis.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/dev-llm-201/blob/main/labs/D4_1_error_analysis.ipynb) |
| 4 | 4.2 A small evaluation set from real tasks | [`D4_2_eval_set.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/dev-llm-201/blob/main/labs/D4_2_eval_set.ipynb) |
| 4 | 4.3 Code checks and one grader | [`D4_3_checks_and_grader.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/dev-llm-201/blob/main/labs/D4_3_checks_and_grader.ipynb) |
| 4 | 4.4 Choose among three models | [`D4_4_model_choice.ipynb`](https://colab.research.google.com/github/SDAIAAcademy/dev-llm-201/blob/main/labs/D4_4_model_choice.ipynb) |

Exercises are marked **✏️ Exercise** and raise `NotImplementedError` until you write them; the cell after each one has a safety net, so the rest of the notebook still runs. Complete versions are in `solutions/`. Self-checks print ✅ or ❌. Each lab writes into its own folder `artifacts/<lab>/` (a fresh copy of the case database for the labs that write), so no lab changes the shared files. Delete `artifacts/` and `cache/` when you are done.

The notebooks are generated from the percent-format sources in `labs/_src/` by `labs/_tools/py2nb.py` (`uv run python _tools/py2nb.py` from `labs/`), which also writes the solutions. Edit the sources, not the notebooks. Each source is also a PEP 723 script: `uv run _src/D1_1_one_gateway.py` runs the solution from end to end.

## The case study: Al-Qatad City Municipality, Public Space Permits Help Desk

Synthetic and ready to use as committed in `data/`; the labs' "today" is 1 February 2027. The municipality, its city, its people and every record are invented.

| Data | File | Contents |
|---|---|---|
| Policy handbook | `data/handbook/PH-01.md` to `PH-18.md` | 18 sections, each in English, then Arabic: four permits, documents, processing times, fees (2026 and 2027), inspections, statuses, cancellation, appeals, renewals, excluded places, personal data, the assistant, complaints |
| Case database (SQLite) | `data/cases.sqlite` | 160 cases, 40 applicants with synthetic phone numbers and email addresses (`example.invalid`), 40 inspection slots, an audit table |
| Citizen requests | `data/requests.jsonl` | 50 requests in English and Arabic, each labelled with intent, case number, permit type, inspection date, district and language |
| Prompt tests | `data/prompt_inputs.jsonl`, `prompts/` | four tasks with five test inputs each; version 1 of the four templates |
| Grounding questions | `data/questions.jsonl` | 30 questions, 22 answerable (with the facts a right answer states and its sections) and 8 the handbook does not answer |
| Raw pairs | `data/raw_pairs/` | three request and response pairs written for the course in the chat-message, item-list and Open Responses shapes (not captured from a live service) |
| Pilot traces | `data/pilot_traces.jsonl` | 60 traces of a pilot week, for error analysis |
| Officer labels | `data/grader_labels.jsonl` | 30 answers labelled supported or unsupported by an officer, for checking a grader |
| Price sheet | `data/price_sheet.json` | paid prices of the three candidate models, read from OpenRouter's models list on 2026-11-24, with their licence tags |
| Reference results | `data/reference/` | the answers the safety nets use |

## Helpers

| Module | What it gives you |
|---|---|
| `gateway.py` | `chat(messages, alias=…, **settings)` returning one provider-neutral `Reply` (text, tool calls, stop, tokens, latency, model, provider); `stream`, `embed`, `http_client`, `price`; retries with backoff and `Retry-After`, fallbacks from `gateway.toml`, a response cache |
| `standin.py` | the scripted stand-in model used without a key |
| `desk.py` | paths, `load_jsonl`, `handbook`, `fresh_db`, `normalise_arabic`, `sources_block`, `keyword_top` (the reference search), quick mode (`pick`) and `check` |
| `permits.py` | the reference tools over the case database (`get_case`, `find_slots`, `book_inspection`), the application-side `confirm`, `tool_schema` and the tool loop `run_loop` |

`_tools/slide_numbers.py` computes the illustrative numbers on the slides; `_tools/py2nb.py` builds the notebooks.

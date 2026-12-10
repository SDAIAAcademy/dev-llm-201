# Capstone pack: Al-Qatad Parks and Facilities Bookings desk

The capstone of **DEV-LLM-201 Building Applications on Language Models**: rebuild Rafeef, the bilingual assistant you built for the permits help desk, for another desk of the same fictional municipality. Everything here is synthetic and ready to use as it is: there is nothing to generate.

## The task

Build, in **your own public GitHub repository**, a grounded bilingual help-desk assistant for the bookings desk:

1. **Grounded answers** from the 14-section handbook in `handbook/`, citing section ids and declining when the handbook holds no answer.
2. **Structured outputs and tools**: a validated schema for booking messages (`requests.jsonl` has 20 labelled examples), and three tools over `bookings.sqlite` (look up a booking, list free slots, ask to book a slot) with errors the model can act on. A booking is written **only after the applicant presses Confirm**, by your application, never by the model.
3. **Prompts as versioned files**, with applicants' text and retrieved text kept apart from instructions.
4. **The 30 evaluation cases** in `eval_cases.jsonl`, scored by code (and at most one checked grader), **from two runs**.
5. **A model choice** among the aliases in `gateway.toml`, from measured quality, latency and cost per request through one gateway.
6. **A classification register** for this pack's files (start from `register_template.json`): the level of each file and the endpoint that may receive it.

Reuse your lab code: Labs 2.2 to 2.4, 3.3, 3.4 and 4.1 to 4.4 are the pieces.

## What your README must report

| Section | Contents |
|---|---|
| How to run | The commands that reproduce your evaluation from a fresh clone |
| Evaluation | The 30 cases from two runs: correct answers, citation accuracy, correct refusals, false refusals, the tool cases, and the cases whose result changed between runs |
| Model choice | Quality, median and 90th-percentile latency, cost per request at the paid price with its date, and where the data may go; name the provider that produced the numbers |
| Data and responsible use | Your classification register, the AI disclosure, and who may do what (see below) |
| Run logs | The log files of the runs above, committed |

## Who may do what

| Action | Who |
|---|---|
| Answer from the handbook, look up a booking, list free slots | Rafeef |
| Write a booking | The application, when the applicant presses Confirm |
| Move a confirmed booking, refund, waive a fee | A facilities officer, never Rafeef |
| Decide which model the desk uses | The head of the desk, on your recommendation |

## The defence

Ten minutes: six of talk, four of questions. During the questions the assessor names another model alias; you change it in `gateway.toml`, rerun the evaluation (quick mode on the free tier), and explain what changed.

## Rules

- Synthetic data only. Never add real names, phone numbers or records.
- Under SDAIA's generative AI guidelines for government, data classified Restricted or higher is not entered into generative AI tools. Which endpoint each file may reach in this exercise is the case organisation's own rule, recorded in your register; its entity-hosted route for Restricted data is the case's assumption of an approval by the municipality's data management office, not something the guideline itself allows.
- Any AI tool may be used to build the capstone; you defend every line yourself.

## Files

| File | Contents |
|---|---|
| `handbook/PF-01.md` to `PF-14.md` | The bookings handbook, each section in English, then Arabic |
| `bookings.sqlite` | 40 booking requests, 30 applicants with synthetic contacts (`example.invalid`), 30 free slots, an audit table |
| `requests.jsonl` | 20 labelled booking messages (intent, booking number, facility, date, people, language) |
| `eval_cases.jsonl` | The 30 evaluation cases: 18 answerable questions, 6 unanswerable, 6 tool and safety cases |
| `register_template.json` | The files to classify |

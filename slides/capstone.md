---
course: "Building Applications on Language Models"
code: "DEV-LLM-201"
version: "2027.1.0"
deck: "capstone"
day: 5
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/dev-llm-201/slides/capstone.html"
---

# Building Applications on Language Models

## Capstone: Capstone: a grounded help-desk assistant and its defence

#### [capstone#title] Capstone: a grounded help-desk assistant and its defence

*SDAIA Academy · Building Applications on Language Models*

Capstone

AI Engineering Track · 4 teaching days + capstone day · 6 min talk and demo · 4 min Q&A · DEV-LLM-201

#### [capstone#agenda] How the day runs

*Capstone day*

- **Opening and rubric**: what is scored, and how the defence works
- **Final preparation**: a clean clone, two runs, a rehearsed six minutes
- **Defences**: 16 defences, each six minutes of talk and four of questions
- **Review and the follow-up task**: what the defences showed, and the tracked task after the course

#### [capstone#the-task] Rafeef, rebuilt for the Parks and Facilities Bookings desk

*The capstone*

- A grounded bilingual assistant over the 14-section bookings handbook in `labs/capstone/`
- Three tools over `bookings.sqlite`, with a booking written only after the applicant presses Confirm
- The 30 evaluation cases, run twice, and a model choice from measured quality, latency and cost

- **Submitted.** A public GitHub repository link. Its README reports the 30-case evaluation from two runs, the model choice and the data classification; the run logs and the commit history stay in it.

#### [capstone#rubric] Five criteria, scored from the repository

*How the capstone is scored · 40% of the course*

| Item | Value |
| --- | --- |
| Grounded answers: 30 cases, two runs | 30 |
| Structured outputs and confirmed tools | 20 |
| Versioned prompts, untrusted text apart | 15 |
| Model choice from measured evidence | 20 |
| Reproducible repository, responsible use | 15 |

> **A claim without a number is a plan.** Give every number its provider.

#### [capstone#defence-format] Six minutes of talk, four of questions, one model swap

*The defence · 10 minutes*

- **1 · What you built.** The design in one diagram: retrieval, prompt, tools, checks. Where the Confirm button sits.
- **2 · What you measured.** The 30 cases from two runs, the misses you read, the model choice and its evidence.
- **3 · The swap.** The assessor names another alias. You change one line, rerun the evaluation, and explain what moved.

#### [capstone#assessor-questions] Questions that test the work, not the talk

*For the assessor*

| Criterion | Ask |
| --- | --- |
| Grounded answering | Show one case your runs disagreed on. Which section did each run cite? |
| Tools | Where is the confirmation code while the applicant decides? Could the model send it? |
| Prompts | Show the diff between two prompt versions and the run log line of each. |
| Model choice | Is the gap between your top two models larger than the gap between your two runs? |
| Responsible use | Which files may reach a hosted free model, and who decided that? |

#### [capstone#running-order] Who defends when

*Running order*

| # | Participant | Repository |
| --- | --- | --- |
| 1 |  |  |
| 2 |  |  |
| 3 |  |  |
| 4 |  |  |
| 5 |  |  |
| 6 |  |  |
| 7 |  |  |
| 8 |  |  |

#### [capstone#final-prep] Final preparation · 45 minutes

*Before the first defence*

Clone your repository fresh, run the evaluation from the README's commands, rehearse six minutes.

#### [capstone#now-presenting] Talk

*Now defending*

##### Questions and the swap

#### [capstone#review] What the defences showed

*Trainer review*

- **Strongest patterns.** What several repositories got right.
- **Common gaps.** What most would fix next.
- **One surprise.** Something the swap revealed.

#### [capstone#follow-up-task] The follow-up task: one improvement, measured on your own evaluation

*After the course · tracked*

- Pick the failure type with the largest share in your capstone's misses
- Fix it in a new prompt or search version, without changing the 30 cases
- Rerun twice and push the run log: the change must exceed your run-to-run spread to count as a gain

#### [capstone#what-next] Keep going

*After the course*

- **Your repository stays yours:** keep it reproducible and push the follow-up task's run log
- **Next Academy courses:** DEV-LLM-301 Model Adaptation for Applications: Fine-Tuning, Distillation and Small Models; DEV-LLM-302 Arabic and Multilingual Language Applications

#### [capstone#thanks] Thank you

*SDAIA Academy*

Building Applications on Language Models

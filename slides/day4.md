---
course: "Building Applications on Language Models"
code: "DEV-LLM-201"
version: "2027.1.0"
deck: "day4"
day: 4
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/dev-llm-201/slides/day4.html"
---

# Building Applications on Language Models

## Day 4: Measuring and choosing

Read the first traces, build a small evaluation set, check it by code and one grader, and choose a model on evidence

#### [day4#title] Measuring and choosing

*SDAIA Academy · Building Applications on Language Models*

Day 4: Read the first traces, build a small evaluation set, check it by code and one grader, and choose a model on evidence

AI Engineering Track · 4 teaching days + capstone day · 4 sessions · 4 labs · DEV-LLM-201

#### [day4#review-day3] A citation that does not hold

*Review · Day 3*

**Question:** The kiosk assistant answers "The awning fee is 400 riyals {MR-07}". MR-07 is about opening hours and contains no fee. Which check catches it before the owner sees it?

- A. The refusal check on unanswerable questions
- B. A check that the citation has the form MR-NN
- C. Running the question a second time
- D. A check that each number is in a cited section

#### [day4#agenda] Measuring and choosing

*Today*

- **Session 1 · Error analysis on the first traces**: Read before you measure: the failures name the checks
- **Session 2 · A small evaluation set from real tasks**: Forty cases drawn from what the desk is really asked, each with its check
- **Session 3 · Code checks and one model-graded check**: Code checks for what code can see, one grader for the rest, checked against people
- **Session 4 · Open-weight versus hosted models and licences**: Quality, latency, cost and licence for three candidates, then one justified choice

### Session 1: Error analysis on the first traces

#### [day4#s1] Error analysis on the first traces

*Session 1*

- Write open notes on real traces before choosing metrics
- Group notes into failure types and count them
- Pick the fix with the largest share of failures

#### [day4#look-before-measuring] Read what the assistant actually did before you decide what to measure

*Before any metric*

1. **1 · Read** real traces, one by one
2. **2 · Note** what went wrong, in plain words
3. **3 · Group** notes into failure types
4. **4 · Count** each type over all traces

> **Metrics chosen in advance** measure what you expected to go wrong. Notes find what does.

#### [day4#open-notes] A note says what happened, not which category it belongs to

*The kiosk desk · an example*

| Trace | Note |
| --- | --- |
| K-03 | Quoted last year's awning fee; this year's rule replaced it. |
| K-07 | Named the Fish Market when the owner's kiosk is in the Spice Market. |
| K-11 | Fine. |
| K-12 | The licence system timed out; the reply said the renewal was done. |

#### [day4#count-types] Turn each failure type into a check, and count it over every trace

*From notes to numbers*

| Failure type (kiosk pilot) | Traces | Share |
| --- | --- | --- |
| Answered from an old rule | 18 | 47% |
| Wrong market named | 9 | 24% |
| No AI disclosure | 6 | 16% |
| Tool error not handled | 5 | 13% |

- Share of the failing traces, not of all traces
- Check the code against your own notes before trusting the counts
- A trace can show two failures; say how you counted

#### [day4#pick-the-fix] Fix the largest share first, unless a rarer failure does more harm

*What to fix first*

- **The largest share.** One fix that removes half the failures is worth more than five that each remove a few.
- **The worst harm.** A failure that discloses personal data or writes a wrong record comes first, whatever its count.

> **Then keep it fixed.** Turn the traces into test cases, so the failure cannot come back unnoticed.

#### [day4#check-error-analysis] Detector and notes disagree

*Checkpoint*

**Question:** Your note on kiosk trace K-12 says "the reply claims a renewal that failed". Your detector finds no failure in K-12. What do you do?

- A. Trust the detector, since code is consistent
- B. Reread K-12, then fix the note or the detector
- C. Ignore it: one trace barely changes the counts
- D. Add a new failure type just for K-12

#### [day4#lab-4-1] Error analysis on the first traces

Lab 4.1 · 35 min

Read 20 of the pilot's 60 traces and write a note on each, group the notes into failure types, count the types over all 60, pick the fix with the largest share and turn three traces into test cases.

[D4_1_error_analysis.ipynb](https://sdaiaacademy.github.io/dev-llm-201/labs/D4_1_error_analysis.ipynb)

- [ ] Read 20 traces and write a note on each (10 min)
- [ ] Group the notes into failure types (8 min)
- [ ] Count the failure types over all 60 (7 min)
- [ ] Pick the fix with the largest share (6 min)
- [ ] Turn three traces into test cases (4 min)
- [ ] ✱ Stretch: Find the failure type that only shows in Arabic

### Session 2: A small evaluation set from real tasks

#### [day4#s2] A small evaluation set from real tasks

*Session 2*

- Sample evaluation cases from real requests by kind
- Write an expected result a check can test
- Version and freeze the set before comparing anything

#### [day4#debrief-4-1] What the pilot traces showed

*After Lab 4.1*

- **The largest share.** Old fees from the 2026 section: a third of the failing traces. One rule in the prompt and one change in the handbook remove it.
- **The worst harm.** Phone numbers read out from cases: few traces, and each one a disclosure of personal data.

#### [day4#what-an-eval-set-is] A fixed list of real inputs, each with a result a check can test

*The evaluation set*

- **Real.** Sampled from what people ask, by kind, with the rare kinds kept.
- **Testable.** Facts to state, a status to report, words that must not appear.
- **Frozen.** A version and a hash; a change is a new version, never an edit.

#### [day4#sample-by-kind] Sample by kind, so no kind of work goes unmeasured

*The kiosk desk · an example*

| Kind of request | Share of traffic | Cases in the set |
| --- | --- | --- |
| Renewal status | About half | 12 |
| Rule book questions | About a third | 10 |
| Questions the rule book does not answer | Few | 4 |
| Transfers and disputes, for an officer | Few | 4 |

#### [day4#expected-results] Write what a check can test, not what a reader would like

*Writing the expected result*

- **Not testable.** "A helpful, accurate answer about awning fees."
- **Testable.** `{"must_state": ["450"], "sections": ["MR-15"], "must_not": ["400"]}`

- Status questions: the real status, read from the database when the set is built
- Unanswerable questions: a refusal, and the human route
- Each case names the check that scores it

#### [day4#freeze] Freeze the set with a version and a hash

*Before comparing anything*

```json
// file: kiosk-eval-v2.json (head)
{"version": "kiosk-eval-v2",
 "frozen_on": "2027-01-20",
 "sha256": "9c1f…",
 "cases": [ … 30 cases … ]}
```

- Every model and every prompt is scored on the same version
- The hash shows any edit, even one space
- Keep some cases aside that you never look at while tuning

#### [day4#check-eval-set] Can you still compare?

*Checkpoint*

**Question:** Halfway through comparing two models on kiosk-eval-v2, you find that one case's expected fee is wrong. What do you do?

- A. Correct the case in v2 and carry on
- B. Leave it: one case out of 30 cannot matter
- C. Fix it in v3 and rerun both models on v3
- D. Drop the case from the results of the second model

#### [day4#lab-4-2] A small evaluation set from real tasks

Lab 4.2 · 35 min

Draw 40 cases from the desk's requests and questions by kind, write the expected result of each, add the hard cases the traces found, tag every case with its check, and freeze the set with a version.

[D4_2_eval_set.ipynb](https://sdaiaacademy.github.io/dev-llm-201/labs/D4_2_eval_set.ipynb)

- [ ] Sample 40 cases by kind (7 min)
- [ ] Write the expected result for each (10 min)
- [ ] Add the hard cases the traces found (7 min)
- [ ] Tag each case with its check (6 min)
- [ ] Freeze the set with a version (5 min)
- [ ] ✱ Stretch: Split off ten cases you never look at while tuning

### Session 3: Code checks and one model-graded check

#### [day4#s3] Code checks and one model-graded check

*Session 3*

- Write code checks for schema, citation and refusal
- Write one model grader for faithfulness
- Measure the grader's agreement with officer labels

#### [day4#debrief-4-2] Forty cases, six hard ones, every one with a check

*After Lab 4.2*

- **What the set covers.** Every kind of request, both languages, and one case for each failure the pilot found.
- **What scores it.** Most checks are exact: facts, statuses, refusals, forbidden words. One is not: whether an answer says only what its sources say.

#### [day4#code-first] Everything exact goes to code: it is free, fast and the same every time

*Checks in code*

| Check | Passes when |
| --- | --- |
| Schema | The output parses into the typed model |
| Citation | Each cited id was given, and each number is in a cited section |
| Refusal | The answer declines exactly when the sources hold no answer |
| Forbidden content | No phone number, email or old fee appears |

#### [day4#one-grader] A grader asks a model one narrow question about one answer

*One model-graded check*

```text
# file: kiosk grader (excerpt)
[system]
You check a market desk's replies. Is
every statement in the reply backed by
the extracts? Answer with one word,
BACKED or NOT_BACKED, then a reason.
[user]
<extract ref="MR-15">…</extract>
<reply>…</reply>
```

- One criterion per grader: faithfulness, not "quality"
- A verdict code can parse, with a reason a person can read
- Unparsable output counts as a failure, never as a pass

#### [day4#grader-agreement] Before trusting a grader, measure it against a person's labels

*Check the checker*

- **80%** agreement with the officer on 40 kiosk replies
- **0.56** Cohen's kappa: agreement beyond chance
- **5 of 15** replies the officer rejected that the grader passed

Read the confusion table: a grader that passes bad answers is worse for an evaluation than one that fails good ones.

#### [day4#fix-the-grader] Group its misses, state the officer's rule, measure again

*Improving the grader*

1. **Misses** where grader and officer disagree
2. **Group** what do the misses share?
3. **One rule** the officer's reason, in one sentence
4. **Remeasure** on the same labels, and on new ones

#### [day4#check-grader] Which check belongs to the grader?

*Checkpoint*

**Question:** The kiosk desk wants four checks on every reply. Which one needs a model grader rather than code?

- A. The reply keeps the rule's conditions
- B. Each cited extract was among those given
- C. Each fee in the reply is in a cited extract
- D. The reply contains no owner's phone number

#### [day4#lab-4-3] Code checks and one grader

Lab 4.3 · 30 min

Write code checks for schema, citation and refusal, write one model grader for faithfulness, measure its agreement with 30 officer labels, and fix the grader's worst miss.

[D4_3_checks_and_grader.ipynb](https://sdaiaacademy.github.io/dev-llm-201/labs/D4_3_checks_and_grader.ipynb)

- [ ] Code checks: schema, citation, refusal (8 min)
- [ ] One grader prompt for faithfulness (7 min)
- [ ] Agreement with 30 officer labels (8 min)
- [ ] Fix the grader's worst miss (7 min)
- [ ] ✱ Stretch: Measure the grader twice and see whether it agrees with itself

### Session 4: Open-weight versus hosted models and licences

#### [day4#s4] Open-weight versus hosted models and licences

*Session 4*

- Run one evaluation set on three models through one gateway
- Report quality, latency and cost per request
- Read a model licence and a hosting term before choosing

#### [day4#debrief-4-3] What the officer's labels taught the grader

*After Lab 4.3*

- **The worst miss.** Polite refusals passed as supported even when the sources held the answer. One sentence stating the officer's rule changed that.
- **The limit.** Thirty labels, all used for tuning. Before the grader scores the capstone, label more and keep some aside.

#### [day4#three-measures] Quality, latency and cost per request, on the same frozen set

*Choosing a model*

- **Quality.** Right answers and right refusals on the evaluation set, from two runs.
- **Latency.** The median, and the slowest tenth that some applicants wait through.
- **Cost per request.** Tokens from the responses, prices from the provider's list on a stated date.

> **One gateway.** Only the alias changes between runs: same prompt, same sources, same settings.

#### [day4#slowest-tenth] The average hides the slow requests; report the tail

*The kiosk desk · illustrative*

- **1.20 s** median
- **1.46 s** mean
- **1.50 s** 90th percentile
- **4.60 s** slowest of 20

Twenty latencies from one kiosk run: two slow requests pull the mean up and stay invisible in the median.

#### [day4#cost-per-request] Cost per request at the paid price, for the same 900 input and 120 output tokens

*The kiosk desk · illustrative*

| Alias | Per request | 5,000 requests |
| --- | --- | --- |
| `gemma-26b-a4b` | $0.000099 | $0.50 |
| `gemma-31b` | $0.000228 | $1.14 |
| `nemotron-ultra` | $0.000714 | $3.57 |

Prices from the course's price sheet, read from OpenRouter's models list on 2026-11-24. The free routes cost nothing and are rate-limited.

#### [day4#open-or-hosted] Open weights can run on the entity's own servers; a hosted-only model cannot

*Where the data may go*

| Kind of model | Where it can run | What you read |
| --- | --- | --- |
| Open weights | A hosted route, or the entity's own servers | The licence, and any use policy it points to |
| Hosted only | The provider's servers only | The provider's terms and where it keeps data |

- SDAIA's guidelines: no data classified Restricted or higher into generative AI tools. Al-Qatad's own entity-hosted route for Restricted data is the case's assumption of its own approval
- An open-weight licence still has conditions: read it, and any policy it points to

#### [day4#write-the-choice] The choice is a paragraph the head of the desk can sign

*The deliverable*

- The model, and the evaluation set version it was measured on
- Quality from two runs, with the spread
- Median and slowest-tenth latency, and the route it was measured on
- Cost at the desk's volume, with the price date
- Where the data may go, under which licence

- **Name the provider.** Numbers from the stand-in are not a model's numbers. The choice says which produced them.

#### [day4#check-model-choice] Is the gap real?

*Checkpoint*

**Question:** On the kiosk set, model X scores 83% and model Y 80%. Two runs of model X alone scored 83% and 77%. What can you conclude?

- A. Model X is better, by three points
- B. Model X is worse, since its second run fell
- C. The gap is within the spread: decide on cost and data
- D. Nothing, until a third model is added

#### [day4#lab-4-4] Choose among three models

Lab 4.4 · 35 min

Run the evaluation set on three candidate models through the gateway, report quality, median and slow latency and cost per request from the price sheet, add each licence, and write the choice with its evidence.

[D4_4_model_choice.ipynb](https://sdaiaacademy.github.io/dev-llm-201/labs/D4_4_model_choice.ipynb)

- [ ] Run the evaluation set on three models (10 min)
- [ ] Latency: median and slowest tenth (6 min)
- [ ] Cost per request from the price sheet (6 min)
- [ ] Licences: open weights or hosted only (5 min)
- [ ] Write the choice with its evidence (8 min)
- [ ] ✱ Stretch: Rerun the winner with another seed and see whether the choice holds

#### [day4#wrap-up] Read the traces, freeze the set, measure the grader and the models

*Day 4 · three things to keep*

- **Error analysis.** Notes first, types second, counts by code, the worst harm first.
- **Evaluation set.** Real cases by kind, testable results, a version and a hash.
- **Choice.** Code checks, one checked grader, two runs, and a paragraph with its evidence.

#### [day4#capstone-brief] Rebuild Rafeef for the Parks and Facilities Bookings handbook, and defend it

*Capstone · tomorrow*

- Start from `labs/capstone/`: a new bilingual handbook, 30 evaluation cases, and a bookings database for your three tools
- A public GitHub repository; its README reports the 30-case evaluation from two runs, the model choice, and the data classification
- Ten minutes: six of talk, four of questions in which the assessor swaps the model alias and you rerun the evaluation

| Criterion | Weight |
| --- | --- |
| Grounded answering on the 30 cases, two runs | 30 |
| Structured outputs and tools | 20 |
| Prompts as versioned code | 15 |
| Model choice from measurements | 20 |
| Repository and responsible use | 15 |

#### [day4#next] Tonight: plan the build; tomorrow: build, check, defend

*Before the capstone day*

- Guided study (60 minutes): a one-page plan: which labs you reuse, the classification register for the capstone files, the order of the build
- Open `labs/capstone/` in your lab environment once, so tomorrow starts with code, not installs
- Bring two questions you expect in your defence

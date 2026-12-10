---
course: "Building Applications on Language Models"
code: "DEV-LLM-201"
version: "2027.1.0"
deck: "day3"
day: 3
language: "en"
view: "trainee"
source: "https://sdaiaacademy.github.io/dev-llm-201/slides/day3.html"
---

# Building Applications on Language Models

## Day 3: Workflows and grounded answers

Fixed workflows first, then answers that come from the handbook, cite it and say when it is silent

#### [day3#title] Workflows and grounded answers

*SDAIA Academy · Building Applications on Language Models*

Day 3: Fixed workflows first, then answers that come from the handbook, cite it and say when it is silent

AI Engineering Track · 4 teaching days + capstone day · 4 sessions · 4 labs · DEV-LLM-201

#### [day3#review-day2] A tool error the model can use

*Review · Day 2*

**Question:** The kiosk desk's `renewal_status` tool receives `"MK 218"`. Which result gives the model the best chance to recover?

- A. Raise an exception so the loop stops at once
- B. Return `{"error": "invalid input"}`
- C. An error naming the format, with an example
- D. Fix the number quietly and return the status

#### [day3#agenda] Workflows and grounded answers

*Today*

- **Session 1 · Fixed workflows before agents**: Most desk requests follow a path you can write down: write it as code first
- **Session 2 · Prompt versus retrieval on demand**: Put the whole handbook in the prompt, or fetch the sections a question needs
- **Session 3 · Keyword and embedding search over a small corpus**: Two ways to find the right section, scored on questions with known answers
- **Session 4 · Citations and saying no answer exists**: An answer cites its section, and a question the handbook does not answer gets a refusal

### Session 1: Fixed workflows before agents

#### [day3#s1] Fixed workflows before agents

*Session 1*

- Draw a request's path before giving a model the choice
- Build a fixed workflow of route, extract, look up and reply
- Compare it with a tool loop on correctness, calls and variance

#### [day3#workflow-or-agent] In a workflow your code fixes the steps; in an agent the model chooses them

*Two designs*

- **Fixed workflow.** Code routes the request, then runs known steps: extract, look up, reply. The model is called where judgement is needed, and nowhere else.
- **Tool loop (agent).** The model sees the tools and decides which to call, in what order, and when to stop. Flexible, and every decision is another call.

> **Start with the workflow.** Give the model a choice only where the path cannot be written down in advance.

#### [day3#draw-the-path] Draw each request's path before you give a model the choice

*The kiosk desk · an example*

1. **Route** one model call: which kind of request?
2. **Extract** the licence number, by code
3. **Look up** the licence record
4. **Reply** from a template, in the owner's language

| Kiosk request | Path |
| --- | --- |
| "Is my renewal done?" | route → look up → reply |
| "What are the market's opening hours?" | route → rule book → answer |
| "I want to dispute my fine" | route → an officer |

#### [day3#measure-both] Compare the two designs on the same requests

*Evidence, not taste*

| Measure | Why it matters |
| --- | --- |
| Correctness | The right path, and the right facts in the reply |
| Model calls | Each call adds latency and, on a paid route, cost |
| Tokens | A loop resends the growing history on every call |
| Variance | How many replies change when you run the same requests again |

#### [day3#when-loop-earns] A loop pays when the next step depends on what the last one found

*When a loop earns its cost*

- The order of steps cannot be fixed in advance
- The number of steps varies with the case
- A wrong step is cheap and can be undone

- **And it still needs.** A bound on steps, tools that check their inputs, confirmation before writes, and saved traces. Day 2's rules apply inside the loop.

#### [day3#check-workflow] Which design?

*Checkpoint*

**Question:** On 20 kiosk requests, a workflow and a tool loop are both right on every status question. The loop used three times the model calls. What do you ship for status questions?

- A. The loop, since it can handle requests nobody planned for
- B. The workflow: equally right, fewer calls, testable steps
- C. Either: the scores are the same, so it does not matter
- D. The loop, with a larger model to cut the number of calls

#### [day3#lab-3-1] A fixed workflow before an agent

Lab 3.1 · 35 min

Write the desk's three request paths as a fixed workflow, run 20 requests through it and through a tool loop, and compare correctness, model calls, tokens and variance before deciding which path earns a loop.

[D3_1_workflow_first.ipynb](https://sdaiaacademy.github.io/dev-llm-201/labs/D3_1_workflow_first.ipynb)

- [ ] Draw the desk's three paths (5 min)
- [ ] Route, extract, look up, reply: as code (10 min)
- [ ] The same 20 requests through a tool loop (8 min)
- [ ] Compare correctness, calls, tokens and variance (8 min)
- [ ] Decide which path earns a loop (4 min)
- [ ] ✱ Stretch: Add a fourth path for complaints without touching the other three

### Session 2: Prompt versus retrieval on demand

#### [day3#s2] Prompt versus retrieval on demand

*Session 2*

- Count what the whole handbook costs in every call
- Fetch only the sections a question needs
- Choose between the two for a stated volume and budget

#### [day3#debrief-3-1] Where each design went wrong

*After Lab 3.1*

- **The workflow.** Lookups and bookings were right by construction. Its misses sat on the handbook path, where the answer depends on finding the right section.
- **The loop.** Read what it did with cancellations and complaints: did it call a tool it had no reason to call?

#### [day3#whole-or-sections] Send the whole rule book, or only the sections a question needs

*Grounding*

- **The whole book in every prompt.** Nothing to search, nothing to miss. Every question pays for every section, and long prompts are slower.
- **Retrieved sections.** Short prompts, low cost. The answer can be no better than the search: a missed section is a wrong answer.

#### [day3#count-the-cost] Price both at the volume you expect, from the provider's price list

*The kiosk desk · illustrative*

- **$6.56** a month, whole rule book (6,400 tokens)
- **$0.86** a month, two sections (700 tokens)
- **$64.16** a month, whole book at 400 sections

5,000 questions a month, 80 output tokens each, at the paid price of `gemma-31b` in the course's price sheet (read 2026-11-24).

#### [day3#tokens-from-usage] Count tokens from the response's usage, not by counting words

*Counting what you pay for*

```python
# file: python
r = G.chat(messages, alias="gemma-31b")
r.input_tokens, r.output_tokens
# what the provider billed for this call
```

- Tokenizers split Arabic and English differently, and differ between models
- The same handbook costs a different number of tokens on each model
- Reasoning tokens are billed as output, though you never see them

#### [day3#stable-prefix] Put what never changes first, the question last

*Order matters*

1. **Rules** the same for every question
2. **Sources** the same when the whole book is sent
3. **Question** different every time

Some providers cache a prompt's repeated beginning and bill it at a lower rate or answer it faster. A stable prefix also makes prompts easier to compare in a diff.

#### [day3#check-retrieval] Whole book or sections?

*Checkpoint*

**Question:** With two retrieved sections the kiosk assistant answers fewer questions right than with the whole rule book. Reading the misses, the right section was not among the two in each case. What do you change first?

- A. Use a larger model for the answers
- B. Tell the model to answer more carefully
- C. Switch to the whole rule book for good
- D. Improve the search, then compare again

#### [day3#lab-3-2] Whole handbook or retrieved sections

Lab 3.2 · 30 min

Count the tokens of the whole handbook, price it per question at 2,000 questions a month, answer ten questions with the whole handbook and with two retrieved sections, and write the desk's choice with its numbers.

[D3_2_prompt_or_retrieval.ipynb](https://sdaiaacademy.github.io/dev-llm-201/labs/D3_2_prompt_or_retrieval.ipynb)

- [ ] Tokens for the whole handbook in the prompt (5 min)
- [ ] Cost per question at 2,000 questions a month (6 min)
- [ ] Answers with the whole handbook (7 min)
- [ ] Answers with two retrieved sections (7 min)
- [ ] Choose for the desk and write why (5 min)
- [ ] ✱ Stretch: Order the sections so the stable part of the prompt comes first

### Session 3: Keyword and embedding search over a small corpus

#### [day3#s3] Keyword and embedding search over a small corpus

*Session 3*

- Normalise Arabic text before keyword search
- Build keyword and embedding search over the handbook
- Score search on hit at 1 and recall at 3

#### [day3#debrief-3-2] Which way did your numbers point?

*After Lab 3.2*

- **Cost.** At the desk's volume the gap between the designs is real but small in money. Check your monthly figures against your neighbour's.
- **Accuracy.** The retrieval design lost points on questions whose section the simple search missed. That is this session's work.

#### [day3#two-searches] Keywords match words; embeddings match meaning

*Two ways to find a section*

- **Keyword search (BM25).** Ranks sections that share rare words with the question. Exact on numbers, names and codes; blind to synonyms.
- **Embedding search.** Turns texts into vectors and ranks by similarity. Finds paraphrases and, with a multilingual model, other languages; can miss an exact code.

> **Use both.** Their errors differ, so a fused ranking usually beats either one.

#### [day3#arabic-text] Fold Arabic spellings on both sides before you match

*Arabic before search*

| Variant | Example | Folded to |
| --- | --- | --- |
| Hamza on alif | إلغاء · أسواق | الغاء · اسواق |
| Taa marbuta | المظلة | المظله |
| Alif maqsura | المبنى | المبني |
| Diacritics, tatweel | رُخْصَة · رخـصة | رخصه |
| Arabic-Indic digits | MK-٠٢١٨ | MK-0218 |

#### [day3#fts5] FTS5 builds the index and ranks with BM25

*Keyword search in SQLite*

```python
# file: python · kiosk rule book
con.execute("""CREATE VIRTUAL TABLE rules USING fts5(
    sid UNINDEXED, body,
    tokenize = 'unicode61 remove_diacritics 2')""")
con.executemany("INSERT INTO rules VALUES (?, ?)",
                [(sid, fold(text)) for sid, text in RULE_BOOK])
con.execute("""SELECT sid FROM rules WHERE rules MATCH ?
               ORDER BY bm25(rules) LIMIT 3""", ('"awning" OR "shade"',))
```

#### [day3#search-metrics] Hit at 1 and recall at 3, on questions whose sections you know

*Measure the search on its own*

| Question's section | Top three found |
| --- | --- |
| MR-04 | **MR-04**, MR-09, MR-01 |
| MR-12 | MR-02, **MR-12**, MR-30 |
| MR-07 | **MR-07**, MR-08, MR-06 |
| MR-21 | MR-03, MR-05, MR-11 |

- **0.50** hit at 1: first result right in 2 of 4
- **0.75** recall at 3: section in the top three in 3 of 4

#### [day3#fusion] Reciprocal rank fusion rewards sections both searches rank well

*Combining rankings*

| Section | Keywords | Embeddings | Score |
| --- | --- | --- | --- |
| MR-12 | 3rd | 1st | 0.0323 |
| MR-04 | 1st | 4th | 0.0320 |
| MR-09 | 2nd | not found | 0.0161 |

- Score: the sum of 1 / (60 + rank) over the lists
- No scores to calibrate: only ranks
- A section found by one search still counts, lower

#### [day3#check-search] Why did the search miss?

*Checkpoint*

**Question:** An owner asks in Arabic about رسوم المظلة. The keyword search returns nothing from the section that begins الرسوم السنوية للمظلات, though the topic is the same. What is the most likely cause?

- A. Its words carry the article and other forms
- B. The section was indexed with diacritics
- C. BM25 does not work on Arabic text at all
- D. The rule book is too long for a keyword search

#### [day3#lab-3-3] Keyword and embedding search

Lab 3.3 · 35 min

Normalise Arabic, build SQLite full-text search and an embedding search over the 18 sections, score both on the 22 answerable questions with hit at 1 and recall at 3, and fuse the two rankings.

[D3_3_search.ipynb](https://sdaiaacademy.github.io/dev-llm-201/labs/D3_3_search.ipynb)

- [ ] Arabic normalisation (6 min)
- [ ] SQLite full-text search over the sections (8 min)
- [ ] Embedding search (8 min)
- [ ] Hit at 1 and recall at 3 (8 min)
- [ ] Fuse the two rankings (5 min)
- [ ] ✱ Stretch: Find the question both searches miss and say why

### Session 4: Citations and saying no answer exists

#### [day3#s4] Citations and saying no answer exists

*Session 4*

- Write a grounded prompt that cites section ids
- Decline when the retrieved sections hold no answer
- Score correctness, citation accuracy and refusals by code

#### [day3#debrief-3-3] The misses that both searches share

*After Lab 3.3*

- **Different errors.** Each search missed questions the other found; fusion kept the better of each.
- **Shared errors.** Where both missed, read the question and the section side by side: the reason is usually in how a word is written.

#### [day3#grounded-prompt] A grounded prompt: sources in marked blocks, rules that say how to use them

*Answering from sources*

```text
# file: kiosk prompt (excerpt)
[system]
Answer only from the rule book extracts.
Cite each extract you used as {MR-07}.
If they do not answer, say so and name
the desk's phone line.
[user]
<extract ref="MR-07">…</extract>
<extract ref="MR-12">…</extract>
Owner's question: …
```

- Every claim points to a section a person can open
- Retrieved text is untrusted too: Day 2's fence applies
- Saying "not in the sources" is an answer, not a failure

#### [day3#check-citations-by-code] Check every citation in code before the answer goes out

*Citations are claims*

| Check | Catches |
| --- | --- |
| Each cited id is one of the sections the prompt gave | A made-up section, or one from memory |
| Each number in the answer appears in a cited section | A fee or a limit taken from somewhere else |
| An answer that is not a refusal cites something | An answer from general knowledge |

#### [day3#refusals] Score refusals both ways: the right ones and the wrong ones

*Saying no answer exists*

- **Correct refusal.** The rule book does not answer, and the assistant says so and names the human route.
- **False refusal.** The answer is in the sections, and the assistant declines anyway. An assistant that refuses everything scores perfectly on the first number.

> **The worst case** is neither: an unanswerable question answered with confidence from a section that looks close.

#### [day3#newer-rules] Tell the model what to do when one section replaces another

*When sources disagree*

**Kiosk owner:** What is the annual awning fee?

**Assistant (weak example):** The awning fee is the amount in last year's schedule {MR-08}.

- Rule books keep old sections next to new ones
- Retrieval may return both; the older may match the question better
- A rule in the prompt, a check in code, and a note to the book's owner

#### [day3#two-runs] Run the whole set twice and report both

*One run is an anecdote*

- At temperature above zero, answers vary between runs
- Even at zero, some routes are not fully deterministic
- Report both runs and the questions that changed, not the better run

- **The capstone asks for this.** The 30-case evaluation is reported from two runs, with the spread between them.

#### [day3#check-grounded] Which number is missing?

*Checkpoint*

**Question:** A kiosk assistant reports: correct refusals 100% on the unanswerable questions, citations valid on every answer. What else must the report show before anyone trusts it?

- A. The median and slowest latency of all the answers
- B. A model grader's opinion of each answer
- C. How many sections the rule book has
- D. Its false refusals on answerable questions

#### [day3#lab-3-4] Ground and score answers on 30 questions

Lab 3.4 · 35 min

Answer the 30 questions from retrieved sections with citations, decline when the sections hold no answer, check every citation by code, score correctness, citation accuracy and refusal rate, and run it twice.

[D3_4_grounded_answers.ipynb](https://sdaiaacademy.github.io/dev-llm-201/labs/D3_4_grounded_answers.ipynb)

- [ ] Answer with section citations (8 min)
- [ ] Decline when the sections hold no answer (7 min)
- [ ] Check every citation by code (6 min)
- [ ] Score correctness, citations and refusals (8 min)
- [ ] Run twice and compare (6 min)
- [ ] ✱ Stretch: Answer in the question's language and check both halves of a section

#### [day3#wrap-up] Fix the path, measure the search, check the answer

*Day 3 · three things to keep*

- **Workflows first.** Code for known paths; a loop only where the path depends on what it finds.
- **Search sets the ceiling.** Fold Arabic, use two searches, fuse them, measure hit at 1 and recall at 3.
- **Grounded answers.** Citations checked in code, refusals scored both ways, two runs reported.

#### [day3#next] Tomorrow: measuring Rafeef, and choosing its model

*Before Day 4*

- Guided study (60 minutes): finish Lab 3.4 and keep its run files
- Read the Parks and Facilities Bookings handbook in `labs/capstone/`: the capstone starts tomorrow
- Write down three ways you have seen Rafeef fail this week

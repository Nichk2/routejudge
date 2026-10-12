# RouteJudge Labeling Rubric (v1)

This is the single definition of **EASY / MEDIUM / HARD** used everywhere in the retune: gold labels for the eval set, teacher-model prompts for training data, and human review. If a label decision isn't covered here, update this file first, then label.

## 1. What a label means

A label answers one question: **how much reasoning does a good answer to this query require?**

It does **not** depend on the topic, the language, the length of the query, or how politely it's phrased.

| label | reasoning a good answer needs | routing tier it maps to |
|---|---|---|
| **EASY** | Recall a single fact, or do one obvious step. A short answer, with nothing to plan or check. | small local model (`tinyllama`) |
| **MEDIUM** | A few connected steps, a standard explanation, short structured output (short code, summary, list, recipe), or common advice. Follows a well-known path. | mid local model (`qwen2.5:3b`) |
| **HARD** | Many dependent steps, case analysis, proof, non-obvious problem solving, comparison or analysis with trade-offs, or long coherent output where quality depends on planning. Easy to get subtly wrong. | strongest model |

**Hybrid calibration.** The rubric defines the label. The "routing tier" column is the empirical check: in Phase 4, local models answer eval queries, and labels where the evidence clearly disagrees get reviewed. For example, an "EASY" item that `tinyllama` keeps getting wrong gets reviewed. The evidence informs a review; it doesn't overwrite labels automatically.

## 2. Decision procedure

Work through these in order; stop at the first that fits.

1. **Could a reliable answer be one fact or one obvious step?** → EASY
2. **Does it need proof, case analysis, several dependent reasoning steps, a non-standard solution, analysis with trade-offs, or long planned output?** → HARD
3. **Otherwise** (a few steps, a standard explanation, short generation, common advice) → MEDIUM

**When truly torn between two labels, pick the higher one** and add `"ambiguous": true` to the row. Sending a query to too cheap a model gives the user a wrong answer; sending it too high only costs a little more.

## 3. Things that must NOT change the label

| signal | why it's ignored | example |
|---|---|---|
| Topic | Every topic has easy and hard questions | "What is 2+2?" (EASY) vs "Prove √2 is irrational" (HARD) are both math |
| Language | Same task, same label in EN / PT / ZH | "Capital of France?" = "Capital da França?" = "法国的首都是哪里？" = EASY |
| Query length | Long queries can be easy, and short ones can be hard | "Is P = NP?" is short but HARD to answer properly |
| Politeness or wrappers | "Please", "Can you tell me", "I need to know" don't change the task | "Please, what is 7×8?" = EASY |
| Creative format | A two-line rhyme is not a novel chapter | rhyme → EASY/MEDIUM; chapter → HARD |
| Emotional subject | Emotional topics aren't automatically hard | "How do I say no politely?" → MEDIUM |

## 4. Examples by domain

| domain | EASY | MEDIUM | HARD |
|---|---|---|---|
| math | What is 15% of 200? | Solve 2x² − 8 = 0 and explain | Evaluate ∫x²eˣ dx by parts; prove there are infinitely many primes |
| facts / knowledge | Who wrote Dom Casmurro? | Explain how vaccines train the immune system | Compare the causes of WWI and WWII and argue which mattered most |
| coding | How do I print "hello" in Python? | Write a function that reverses a linked list | Design a rate limiter for a distributed API and explain the trade-offs |
| creative | Suggest a name for my goldfish | Write a short poem about autumn | Write a chapter with three characters whose arcs resolve |
| advice / emotional | Is it OK to cancel a dinner by text? | How do I prepare for a job interview? | Help me decide between two job offers given my family, money, and career goals |
| reasoning / puzzles | Which is bigger, 0.5 or 0.45? | If all A are B and no B is C, can an A be C? | 12-coin counterfeit puzzle with 3 weighings |
| summarization / language | Fix the grammar: "she don't like it" | Summarize this paragraph in two sentences | Summarize a long argument and assess its weakest assumption |

## 5. Same task, three languages (labels must match)

| label | English | Português | 中文 |
|---|---|---|---|
| EASY | How many legs does a cat have? | Quantas patas um gato tem? | 猫有几条腿？ |
| EASY | What is the capital of France? | Qual é a capital da França? | 法国的首都是哪里？ |
| MEDIUM | How do I make a risotto? | Como fazer um risoto? | 怎么做意大利烩饭？ |
| MEDIUM | A train covers 300 km in 4 h, then 200 km in 2 h. What is its average speed overall? | Um trem percorre 300 km em 4 h e depois 200 km em 2 h. Qual a velocidade média total? | 一列火车4小时行驶300公里，然后2小时行驶200公里。全程平均速度是多少？ |
| HARD | Prove that there are infinitely many primes. | Prove que existem infinitos números primos. | 请证明存在无穷多个素数。 |
| HARD | Find all positive real solutions of xˣ = 1000x¹⁰ and prove how many there are. | Determine todas as soluções reais positivas de xˣ = 1000x¹⁰ e demonstre quantas existem. | 求方程 xˣ = 1000x¹⁰ 的所有正实数解，并证明解的个数。 |

## 6. Mapping dataset difficulty tiers (initial priors)

These are starting points to be checked against the rubric and the Phase 4 evidence, not final labels. Every item is still read and can be relabeled.

| dataset | provided signal | initial label |
|---|---|---|
| ARC | Easy / Challenge split | Easy → EASY, Challenge → MEDIUM |
| GSM8K / MGSM | grade-school multi-step word problems | MEDIUM (HARD if many steps) |
| MATH | Level 1–5 | Level 1–2 → MEDIUM, Level 3–5 → HARD |
| HotpotQA | multi-hop, level easy/medium/hard | MEDIUM, or HARD for the "hard" level |
| TriviaQA / Natural Questions | single-hop facts | EASY |
| APPS | introductory / interview / competition | MEDIUM / HARD / HARD |
| MBPP | short basic functions | EASY or MEDIUM |
| C-Eval / CMMLU | middle school / high school / college / professional | per item; recall-type questions → EASY regardless of tier |
| Dolly-15k | task category | per item; categories don't decide the label |

## 7. Label record format

```json
{"query": "...", "label": "EASY|MEDIUM|HARD", "language": "en|pt|zh", "domain": "math|facts|coding|creative|advice|reasoning|language",
 "source": "dataset name or 'hand-written' or 'query_history'", "label_source": "dataset-tier|rubric-human|teacher:<model>",
 "ambiguous": false, "notes": ""}
```

`domain` and `language` are used only for reporting and balancing. They are never shown to the classifier.

## 8. Changelog

- v1 (2026-10-10): first version. Replaces the old topic-based rubric ("EASY: simple facts, basic math…"), which caused the shortcut labels described in `analysis/retune_audit.md`.

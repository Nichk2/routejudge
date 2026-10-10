# Eval set — gold_v1

The frozen held-out test set for the classifier retune. Every model (the old v2 router, and the retrained TinyLlama and Qwen) is scored on this same file, so their numbers are directly comparable.

## Composition

337 items, labeled under [docs/labeling_rubric.md](../docs/labeling_rubric.md).

- **Labels:** EASY 110 · MEDIUM 120 · HARD 107
- **Languages:** English 122 · Portuguese 105 · Chinese 110
- **Domains:** math, facts, coding, creative, advice, reasoning, language

Every language × domain × label cell has 4–8 items. The cap keeps any one cell from dominating the averages.

| source | items | why |
|---|---|---|
| Hand-written | 202 | Fill cells no dataset covers (e.g. EASY creative, HARD advice, most Portuguese/Chinese cells); many are parallel EN/PT/ZH versions of the same task |
| Public datasets | 104 | Independent questions with reference answers: ARC, Natural Questions, HotpotQA, GSM8K, MATH-500, MBPP, Dolly-15k, MGSM (zh), C-Eval (zh) |
| Real RouteJudge queries | 31 | `leaderboard.db` query history, mostly Portuguese |

## How it was built

```
build_candidates.py → candidates_v1.jsonl   seeded dataset samples with prior labels (from dataset tiers)
review_v1.py                                gold label per candidate; 28 of 107 priors overridden
handwritten_v1.py                           gap-filling items
build_gold.py       → gold_v1.jsonl         merge, de-duplicate, cap per cell, assign eval_id
```

Rebuild: `HF_HOME=<cache outside repo> venv/bin/python eval/build_candidates.py`, then `python3 eval/build_gold.py`.

## Rules

- **Frozen.** Once tagged `eval-v1`, `gold_v1.jsonl` is never edited. Corrections go into `gold_v2`, and runs record which version and hash they used.
- **Never trained on.** Training data must exclude these queries and close paraphrases of them.
- **Domain and language are reporting fields only.** The classifier sees only the query text.

## Known limitations

- Labels were assigned by an LLM (Claude) following the rubric, then spot-checked by the project owner. There is no native Chinese reviewer.
- About 60% of items are hand-written, so the set reflects the author's view of typical queries more than real traffic. The 31 real queries partly offset this.
- C-Eval is CC BY-NC-SA (non-commercial). That's fine for a portfolio, but those items would need replacing for commercial use.

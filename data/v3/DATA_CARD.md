# Data card — RouteJudge classifier training data v3

Training data for the EASY / MEDIUM / HARD query-difficulty classifier, built in Phase 5 of the retune. It replaces the v2 data that the audit (`analysis/retune_audit.md`) found to be topic-labeled, English-only and leaked into its own validation set.

The data files are **not in git** because they contain real WildChat user messages. The scripts in this folder rebuild them exactly (fixed seeds), and the hashes below identify the exact version used by each training run.

| file | rows | sha256 |
|---|---|---|
| `pool_raw.jsonl` | 11,284 | `55490556d01a97df3459950313021be6f94f3529abd8eedd9541b4edb47f26e0` |
| `train.jsonl` | 8,213 | `ee267a7a6765fb4c97598f4c1444ec784258b1c432e9ee93db32f175d8b7f713` |
| `valid.jsonl` | 912 | `03758b377473054853d27679af761c4451240d724d8a28850243dab675b1a5f8` |

## How it was built

```
build_pool.py   collect + clean + remove eval leakage   -> pool_raw.jsonl      (local, free)
label_job.py    teacher labels, quality gate first       -> pool_labeled.jsonl  (Modal, ~5 H100-minutes)
build_train.py  clean, balance, check shortcuts, split   -> train / valid       (local, free)
```

## Sources

| source | language | rows in train | license |
|---|---|---|---|
| WildChat-1M (first user turn of real conversations) | EN, PT, ZH | 4,280 | ODC-BY |
| Dolly-15k | EN | 784 | CC BY-SA 3.0 |
| Alpaca-PT (machine-translated instructions) | PT | 584 | CC BY-NC 4.0 |
| alpaca-zh | ZH | 575 | CC BY 4.0 |
| MATH (train, levels 1–5) | EN | 427 | MIT |
| LeetCode (Easy / Medium / Hard) | EN | 380 | Apache 2.0 |
| C-Eval (dev + test splits) | ZH | 292 | CC BY-NC-SA 4.0 |
| GSM8K (train) | EN | 276 | MIT |
| ARC (train) | EN | 253 | CC BY-SA 4.0 |
| GSM8K_zh (train) | ZH | 226 | MIT |
| HotpotQA (train) | EN | 217 | CC BY-SA 4.0 |
| Natural Questions (train) | EN | 210 | CC BY-SA 3.0 |
| MBPP (full: train / validation / prompt) | EN | 146 | CC BY 4.0 |

Two sources (Alpaca-PT, C-Eval) are non-commercial, which is fine for a portfolio project. Nothing in the training data was hand-written by the author or by Claude. Hand-written items exist only in the eval set, so the model can't score well by recognizing their writing style.

## Labels

- **Rubric:** `docs/labeling_rubric.md`. Difficulty is how much reasoning a good answer needs, independent of topic, language or phrasing.
- **Teacher:** Mistral Small 3.2 24B Instruct (Apache 2.0), temperature 0, run once with vLLM on Modal. It outputs a short reason, a domain and a label for each query.
- **Quality gate**, run before any pool labeling, on the 337 eval-v1 items: **79.2% agreement** with the gold labels (EN 78.7, PT 81.0, ZH 78.2; threshold 75%). There were no EASY↔HARD confusions. The gate was run once and the prompt was not tuned to it.
- **Known teacher bias:** on the eval set its errors lean low (43 below gold vs 27 above, mostly MEDIUM → EASY). A model trained on these labels may inherit a slight tendency to under-route; watch `under_routing_rate` after training.

## Filters and what they removed

| step | removed | why |
|---|---|---|
| WildChat: toxic flag, jailbreak / NSFW patterns, length outside 10–1,500 chars | (applied while sampling) | not useful difficulty examples |
| WildChat: max 5 rows per opening phrase | (applied while sampling) | one user's 100+ templated Portuguese requests dominated the first build |
| Exact / normalized match with eval-v1 | 0 | leakage |
| Near-duplicate of an eval-v1 item (multilingual embeddings, cosine ≥ 0.85) | 42 | leakage, including cross-language copies |
| Same first 7 words as an eval-v1 item | 18 | template siblings of eval items |
| Teacher vs dataset tier differ by two levels (EASY vs HARD) | 32 | one of the two is clearly wrong |
| Balancing caps | 2,109 | see below |

## Balancing

- In each language, EASY and MEDIUM are capped at 1.6× that language's HARD count. HARD is the scarcest label, especially in Portuguese, where real users asked few hard questions.
- Within each language × label cell, rows are drawn round-robin across domains, and no domain may exceed 50% of the cell.

## Shortcut checks

How well a trivial rule predicts the label in `train + valid`. Lower means fewer shortcuts.

| rule | accuracy |
|---|---|
| Always predict the most common label | 40.7% |
| Majority label per **domain** | **52.8%** (old v2 data, per category: **84.3%**) |
| Majority label per language | 40.7% |
| Majority label per length bucket | 42.3% |
| Majority label per source | 50.6% |

The remaining domain correlation (facts questions are 60% EASY) partly reflects real traffic. Removing more of it would have meant dropping about 1,200 EASY rows and skewing the label balance.

## Composition (train)

| domain | EASY | MEDIUM | HARD |
|---|---|---|---|
| facts | 1,508 | 637 | 370 |
| coding | 128 | 838 | 511 |
| creative | 108 | 511 | 525 |
| advice | 54 | 470 | 310 |
| math | 525 | 520 | 243 |
| language | 380 | 342 | 114 |
| reasoning | 10 | 26 | 83 |

## Known limitations

- **Thin cells:** EASY coding, creative and advice (54–128 rows), and the reasoning domain overall (119 rows; the teacher rarely assigned it, putting most puzzles under math or facts). The eval set has dedicated cells for these, so weaknesses there will be visible.
- **Labels are machine-generated.** Expect roughly 20% disagreement with careful human labels, mostly between neighboring labels.
- **Portuguese HARD** has only 353 training rows.
- **Alpaca-PT** is machine-translated, so some Portuguese is unnatural. WildChat supplies the natural Portuguese.

# Phase 5 — Training data plan

Goal: a training set that teaches the classifier **reasoning depth, not topic**, in English, Portuguese and Chinese, without overlapping the frozen eval set (`eval-v1`).

## 1. What changes compared with the old data

| old data (audit) | new data |
|---|---|
| 700 seed questions written from templates, each expanded with 6 wrapper phrases ("Please…", "Help me…") | ~8,000 distinct real or dataset queries, no wrapper phrases |
| English only | EN ~40% · PT ~30% · ZH ~30% |
| Labeled by GPT-4o-mini with a topic rubric ("EASY: basic math") | Labeled by an open-weights teacher using `docs/labeling_rubric.md` |
| Category alone predicted the label 85% of the time | Every domain has all three labels; this is checked before training |
| Valid set = paraphrases of train | Split grouped by source item; eval-v1 kept fully separate |

## 2. Sources (all free; licenses recorded per row)

| language | source | what it adds | target rows* |
|---|---|---|---|
| EN | **WildChat-1M** (real user chats, first user turn) | real phrasing and topic mix | 1,500 |
| EN | Dolly-15k (excluding the 31 items used in eval) | creative, advice, summarization, classification | 800 |
| EN | ARC train, Natural Questions train, HotpotQA train | facts, from one-hop to multi-hop | 800 |
| EN | GSM8K train, MATH train (levels 1–5) | math across the whole difficulty range | 800 |
| EN | MBPP train/validation, LeetCode (Easy / Medium / Hard) | coding from one-liners to hard algorithms | 600 |
| PT | **WildChat-1M (Portuguese)** | real Portuguese user queries | 1,500 |
| PT | Alpaca-PT (machine-translated instructions) | broad task coverage | 1,000 |
| ZH | **WildChat-1M (Chinese)** | real Chinese user queries | 1,500 |
| ZH | alpaca-zh, GSM8K_zh train, C-Eval dev/test splits | general tasks, math, exam questions | 1,200 |

\*Rows collected into the raw pool before labeling (~12,000 raw). After labeling, balancing and filtering, the expected size is ~8,000 train + ~800 validation.

Not used: CMMLU (its loader no longer works), APPS (same), and anything written by me. Hand-written items exist only in the eval set; keeping them out of training prevents the model from learning my writing style instead of difficulty.

## 3. Keeping the eval set clean (leakage checks)

Applied before labeling, and the counts are reported:

1. **Different splits:** eval used the *test/val* splits of ARC, NQ, GSM8K, MATH, MGSM and C-Eval; training uses *train/dev* splits only. Dolly's 31 eval items are excluded by ID.
2. **Exact and normalized matches** against all 337 eval queries are dropped.
3. **Near-duplicates:** a local multilingual embedding model (free, runs on the Mac) compares every training query with every eval query. Anything above a similarity threshold (starting at 0.85, tuned by inspecting borderline pairs) is dropped. This catches paraphrases and cross-language copies of eval items.
4. **WildChat filtering:** only the first user message; toxic-flagged rows removed; lengths between 10 and 1,500 characters; duplicates removed.

## 4. Labeling

**Teacher: Mistral Small 3.2 24B Instruct (2506).** Apache 2.0, no gated access, officially supports EN/PT/ZH, and not from the Qwen family, so the Qwen classifier isn't trained on labels from its own family. (The plan first named 3.1; 3.2 is the newer release of the same model, with better instruction following. Mistral Small 4 exists but is 119B and would need larger, more expensive GPUs.)

- The prompt contains the full rubric (`docs/labeling_rubric.md`) plus its examples. The output is `{"label", "domain", "reason"}`, at temperature 0.
- Where a dataset has its own difficulty tier (MATH levels, ARC Easy/Challenge, LeetCode difficulty, C-Eval school level), the teacher's label is compared with it. Rows where the two disagree by two tiers (EASY vs HARD) are dropped as unreliable.
- **Quality gate, before anything is used:** in the same Modal job, the teacher also labels the 337 eval-v1 queries, and its agreement with the gold labels is measured. Target: **≥ 75% agreement overall and in each language.** If it falls short, we stop and discuss before using any labels. This check is run once and only reported; the teacher prompt is not tuned to raise it, since that would quietly fit the eval set.

## 5. Balancing and split

- Each language × domain × label cell is capped, so no single cell (for example "EN facts EASY") dominates. The label mix in training is about one-third each.
- Before training, the "category shortcut" from the audit is recomputed: how accurate is always guessing each domain's most common label? Target: **well below the old 85%**, ideally under 50%.
- Train / validation split 90/10, **grouped by source item**. The validation set is used during training to pick the best checkpoint. **eval-v1 is never used for any training decision**; it's only for the final score.

## 6. What runs where, and cost

| step | where | cost | approval |
|---|---|---|---|
| 5a. Collect the raw pool, filter, check leakage | Mac (local) | free | — |
| 5b. Teacher labels the pool + quality gate on eval-v1 | **Modal**, 1 job, H100 80 GB (or A100 80 GB) | **~$2–4** (estimate: ~25–40 GPU-minutes including model download; I'll confirm against current Modal pricing first) | **your OK before running** |
| 5c. Balance, split, statistics, data card | Mac (local) | free | — |

## 7. Outputs

- `data/v3/pool_raw.jsonl`, `data/v3/train.jsonl`, `data/v3/valid.jsonl`
- `data/v3/DATA_CARD.md`: sources, licenses, filters, counts, leakage results, teacher agreement, shortcut check
- A run-log record for the labeling job (teacher model, prompt hash, cost, agreement)

## 8. Open decisions

1. **WildChat text in git.** WildChat is ODC-BY licensed and anonymized, but it contains real people's messages. Proposal: commit the scripts, hashes and data card, but keep the data files themselves out of the public repo, since they can be rebuilt from the scripts.
2. **Modal account.** The job needs the Modal CLI logged in on this Mac (`modal token`). I'll check it read-only before 5b.

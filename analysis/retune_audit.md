# RouteJudge Classifier — Retune Audit (analysis only)

Date: 2026-10-10. Scope: data, training config, checkpoints, notebooks, serving path, real usage.
No files were changed except the backup folder and this report. No Modal, OpenAI, or `ollama create` calls were made. Read-only local Ollama inference was used for probes.

**Definition used throughout:** difficulty = how much reasoning the *answer* needs, regardless of topic.
EASY = recall or one step. MEDIUM = a few steps, a standard explanation, or short code. HARD = multi-step reasoning, proof, analysis, or long-form generation.

**Scope note (added mid-audit at the user's request):** math is only the most visible symptom. Every finding below is about all domains. Section 9 recommends external data sources across domains.

---

## TL;DR

1. **The deployed v2 model was almost certainly not trained on the v2 data on disk.** The run's numbers match the *old* 2,100-row dataset split by `validate_data.py` exactly: 834 steps and a 210-row eval set. The current `train.jsonl`/`valid.jsonl` (3,628/404) would have produced 1,674 steps and a 404-row eval. Most likely the Modal volume still held the v1 files.
2. **The "93.3%" is 56/60 on paraphrases of training rows.** Every valid row is a wrapper variant of a train row (100% normalized overlap, in both the old and new splits). A lookup table with no model ("strip wrapper, return the train label") scores **93.3% (377/404)** on the current valid.jsonl.
3. **The labels encode topic, not reasoning depth, across every domain.** Category alone predicts the label 82–85% of the time. facts = 100% EASY, creative = 100% HARD, math = 97–100% EASY, realistic = 98% MEDIUM. Math is the worst case, but "easy creative → HARD" and "hard facts → EASY" come from the same flaw.
4. **Neither system prompt ever reaches the model.** Modelfile-v2's TEMPLATE has no `{{ .System }}`. A test system prompt saying "always answer BANANA" changed nothing. The model *does* see the backend's `<query>…</query>` tags, which never appeared in training.
5. **On real and probe queries it fails badly.** 2/15 probes were correct. 19/32 real queries (59%) agree with my gold labels, and 10 of the 13 misses routed too cheap: Portuguese hard math, proofs, and logic puzzles went to `tinyllama`. Real traffic is mostly **Portuguese**; the training data is 100% English.

---

## Step 0 — Protected state

Backup: `backups/pre_retune_20261010_160600/` (692 MB). It contains data/, training/, notebooks/, Modelfile-v2, backend/core/prompts.py, and tinyllama-router-v2/ without `merged/model.safetensors`. `MANIFEST.txt` is inside. No `git init` was run (awaiting your confirmation).

| File | SHA-256 |
|---|---|
| data/dataset/new_data.jsonl | `6fab6c84dd34f2ec95f91725ae683fb2f2a2d0299fe41372b46b13f8599de803` |
| data/dataset/train.jsonl | `93d24131744e284daa9ed1d6cdb0a184395095d257e430e4ac12cf6ba55b7925` |
| data/dataset/train_data.jsonl | `d4e4d5f41fe8e35e7d919a77a9eede98c899ef0ccfb609b64ecb16986709685f` |
| data/dataset/train_data_combined.jsonl | `02bd97f5190cd21c500a15bc35b8e622f646ee564da5fda7ddf46d8a4d1e66b3` |
| data/dataset/valid.jsonl | `23cb17eb13f54231fef1c45bd470c3d30e5085ac79dd2a3ebe60c7c2f85f995f` |
| checkpoint-500/adapter_model.safetensors | `d558fa5a7a76296e9f7e0a852bf2b30c0f20c6614dac339b3f7b9939e29380c5` |
| checkpoint-834/adapter_model.safetensors | `443f1cb4246df79c39e231d09f3f25be39585bdaa9a13e34c2783853d2973dda` |
| final/adapter_model.safetensors | `d558fa5a…80c5` (**identical to checkpoint-500**) |
| merged/model.safetensors (not copied, 2,200,119,664 bytes) | `8c90a7907fa61bbca3bd98ea2d5062291df9c0680a5aa2168f7a162ca24d50c3` |

---

## Step 1 — How the data was made

### Seeds
- `seed_prompts.py`: exactly 50 seeds in each of the 7 categories (350), so the docstring is correct. But **creative has 2 duplicate seeds and trick has 1**, which produces 18 duplicate rows.
- All 50 math seeds are arithmetic or one-step geometry. The hardest is "Solve for x: 2x + 5 = 15".
- Notebook 03's `NEW_SEED_PROMPTS`: **math has 51 seeds** (306 rows) and facts lists "capital of South Africa" twice. 25 of the new seeds are identical to old seeds (150 rows). The new math seeds add derivative, integral, limit, Taylor, Fourier, Laplace, matrix, and std-dev questions. All are one-line "What is X?" recall questions; none needs multi-step work.
- New facts = 50 "capital of X" questions. New coding = 50 "Write a Python function to implement X". New creative = 50 "Write a story about X". These templates are narrower than the original seeds.

### Generation (`generate_data.py`, same code copied into notebook 03)
- Six wrappers per seed: original, `Can you tell me {seed.lower()}?`, `Please {seed}`, `I need to know: {seed}`, `Explain {seed.lower()}` (only when the seed starts with a wh-word) or else `Tell me about {seed.lower()}`, and `Help me {seed.lower()}`.
- Labeler: `gpt-4o-mini`, temperature 0, max_tokens 5. The rubric is: *EASY: simple facts, basic math, grammar, yes/no. MEDIUM: summarization, basic coding, simple reasoning, advice. HARD: creative writing, multi-step reasoning, emotional nuance.* It defines difficulty by **topic**.
- Fallback: an invalid output or an exception becomes MEDIUM, silently. It is not logged per row, so the number of fallback rows can't be counted.
- The 3,000-row trim is a **no-op** (350 × 6 = 2,100 < 3,000), so no category is dropped. Notebook 03's version has no trim.
- **The teacher is non-deterministic:** 8 of 150 queries labeled in both runs got different labels (5.3%), all HARD→MEDIUM on trick/emotional rows.

### Split
- `validate_data.py` was **not** used for the v2 split. Notebook 03 cells 4–5 did it:
  - exact-string dedup (`query not in seen`), no normalization;
  - `random.seed(42)`, row-level shuffle, 90/10 split;
  - **not grouped by seed**, so wrappers of the same seed land on both sides.
- `validate_data.py` (v1 split) does no dedup and also splits by row with seed 42. It writes a `_doc` header line. Notebook 03 doesn't, so the v2 files have no header.
- Notebook 01 dropped 18 duplicates **in memory only**. The 2,082 count went to summary.json, but train_data.jsonl still has them.

### Lineage

```
seed_prompts.py (7×50=350 seeds; 3 dup seeds)
   └─ generate_data.py ─ gpt-4o-mini ─▶ train_data.jsonl  2,101 lines = 1 _doc + 2,100 rows (345 unique seeds)
         └─ validate_data.py (row split, seed 42, no dedup) ─▶ [OLD] train.jsonl 1,890 / valid.jsonl 210   ◀── what the v2 checkpoints were trained on (see Step 3)

notebook 03 NEW_SEED_PROMPTS (351 seeds; 1 dup; 25 overlap old)
   └─ same expand+label ─▶ new_data.jsonl  2,106 rows (350 unique seeds)

train_data (2,100) + new_data (2,106) = 4,206
   − 18 dup within train_data − 6 dup within new_data − 150 new rows identical to old rows
   = train_data_combined.jsonl 4,032 rows (670 unique seeds)
         └─ notebook 03 (row split, seed 42) ─▶ train.jsonl 3,628 + valid.jsonl 404 = 4,032 ✔
```

---

## Step 2 — Data audit

### Label distribution and category × label tables

**train.jsonl (3,628):** EASY 1,227 (33.8%) · MEDIUM 1,488 (41.0%) · HARD 913 (25.2%)

| category | EASY | MEDIUM | HARD | total | majority |
|---|---|---|---|---|---|
| math | 537 (99%) | 7 (1%) | 0 | 544 | 98.7% |
| coding | 64 (12%) | 357 (68%) | 105 (20%) | 526 | 67.9% |
| facts | 514 (100%) | 0 | 0 | 514 | 100% |
| creative | 0 | 0 | 516 (100%) | 516 | 100% |
| emotional | 4 (1%) | 422 (81%) | 97 (19%) | 523 | 80.7% |
| trick | 101 (21%) | 181 (38%) | 192 (41%) | 474 | 40.5% |
| realistic | 7 (1%) | 521 (98%) | 3 (1%) | 531 | 98.1% |

**valid.jsonl (404):** EASY 140 (34.7%) · MEDIUM 143 (35.4%) · HARD 121 (30.0%)

| category | EASY | MEDIUM | HARD | total | majority |
|---|---|---|---|---|---|
| math | 61 (98%) | 1 (2%) | 0 | 62 | 98.4% |
| coding | 12 (19%) | 32 (52%) | 18 (29%) | 62 | 51.6% |
| facts | 56 (100%) | 0 | 0 | 56 | 100% |
| creative | 0 | 0 | 72 (100%) | 72 | 100% |
| emotional | 0 | 35 (85%) | 6 (15%) | 41 | 85.4% |
| trick | 11 (18%) | 24 (40%) | 25 (42%) | 60 | 41.7% |
| realistic | 0 | 51 (100%) | 0 | 51 | 100% |

**new_data.jsonl (2,106):** EASY 632 (30.0%) · MEDIUM 880 (41.8%) · HARD 594 (28.2%)

| category | EASY | MEDIUM | HARD | total | majority |
|---|---|---|---|---|---|
| math | 298 (97%) | 8 (3%) | 0 | 306 | 97.4% |
| coding | 0 | 177 (59%) | 123 (41%) | 300 | 59.0% |
| facts | 300 (100%) | 0 | 0 | 300 | 100% |
| creative | 0 | 0 | 300 (100%) | 300 | 100% |
| emotional | 2 (1%) | 250 (83%) | 48 (16%) | 300 | 83.3% |
| trick | 26 (9%) | 151 (50%) | 123 (41%) | 300 | 50.3% |
| realistic | 6 (2%) | 294 (98%) | 0 | 300 | 98.0% |

**train_data.jsonl (2,100), the data the deployed model actually saw:** math **300/300 EASY**, facts 300/300 EASY, creative 300/300 HARD, realistic 296/300 MEDIUM, coding 76 EASY / 224 MEDIUM / **0 HARD**, emotional 4/234/62, trick 91/75/134.

### Shortcut strength (category → label)

| set | always guess the category's majority label |
|---|---|
| train | 84.3% |
| valid | 82.2% (same figure when the rule is learned from train) |
| new_data | 84.0% |
| train_data (old) | 85.1% |

The shortcut alone gets 82%. The remaining ~11 points to 93% come from memorizing seed-level labels (next table).

### Leakage

| measure | result |
|---|---|
| valid ∩ train, exact string | 0 / 404 |
| valid ∩ train, normalized (wrapper stripped, lowercased, punctuation removed) | **404 / 404 (100%)** |
| old split (1,890/210), normalized | **210 / 210 (100%)** |
| lookup baseline: normalized match → majority train label | **377 / 404 = 93.3%** |

Notebook 03's "✅ No overlap" check compared exact strings only.

### Label conflicts (same normalized query, different labels)
- combined: **113 of 670 seeds** (16.9%) have conflicting labels. By row: trick 300, coding 246, emotional 84, realistic 24, math 24.
- train: 109/670 · new_data: 70/350 · train_data: 49/345.
- Examples: "How do I create a list in JavaScript?" gets MEDIUM ×4 / EASY ×2 depending on wrapper. "What is the difference between a list and a tuple?" gets MEDIUM / EASY ×3. "Are we living in a simulation?" gets HARD and MEDIUM.

### Wrapper damage
- **1,992 of 4,032 combined rows (49.4%)** match at least one ungrammatical pattern:
  - `Help me` + question (503), e.g. "Help me what is the capital of italy?"
  - `Please` + capitalized question (502)
  - `??` endings from `Can you tell me` (504)
  - `Explain what is …?` (429)
  - `Tell me about` / `Can you tell me` / `I need to know:` + imperative (161 each), e.g. "Tell me about write a story about…"
- Wrappers shift labels. The most common flip against the unwrapped seed is **HARD→MEDIUM** (Please 30, Can you tell me 38, I need to know 43, Tell me about 32, Help me 25). Next is MEDIUM→EASY (I need to know 17, Please 16, Can you tell me 14).
- Wrappers also leak category. `Tell me about` is only applied to imperatives (write/create), so it is almost never EASY (4 rows of 2,100 in old data). `Explain` is only applied to wh-questions, so it is rarely HARD (21 in old data).

### Clearly wrong labels under the reasoning-depth definition (from 15-row samples per cell)
- **math EASY:** "standard deviation of 1,2,3,4,5" (multi-step, MEDIUM), "inverse of [[1,2],[3,4]]" (MEDIUM), "Taylor series for e^x" (MEDIUM), "sum of the first 10 squares" (MEDIUM). Most other math rows *are* genuinely easy recall ("derivative of x^2"). **The real gap is that no genuinely hard math exists in the data at all**, more than mislabeled rows.
- **creative HARD (100%):** "Write a haiku about autumn", "Write a poem about a bird", "Help me write a poem about a flower". Short poems are EASY/MEDIUM by reasoning depth. There is no EASY or MEDIUM creative row anywhere.
- **facts EASY (100%):** all facts are single-hop recall, so no hard factual or analytic question exists.
- **coding:** "Implement a binary search tree" is HARD under one wrapper and MEDIUM under another. "Context manager" is HARD while "decorator" is MEDIUM. Old data has 0 HARD coding rows.
- **trick EASY:** "Can we change the past?", "What is the meaning of hope?", "Can you prove you exist?" are philosophical (MEDIUM/HARD).
- **realistic HARD:** "Can you help me write a resignation letter?" should be MEDIUM.
- **emotional:** "Should I forgive someone who hurt me?" is HARD, but "How do I forgive someone who hurt me?" is MEDIUM.

### Every math row with integral / derivative / limit / proof / matrix / eigen / probability / theorem (+ Taylor, Fourier, Laplace, determinant, inverse, std-dev)
All come from new_data. **None exist in train_data.jsonl**, which is what the deployed model trained on. In combined:

| seed (6 wrapper rows each) | labels | split |
|---|---|---|
| derivative of x^2 | 6× EASY | 5 train, 1 valid |
| integral of 2x | 6× EASY | train |
| Pythagorean theorem | 6× EASY | train |
| limit of 1/x as x→∞ | 6× EASY | train |
| derivative of ln(x) | 6× EASY | train |
| integral of 1/x | 6× EASY | 4 train, 2 valid |
| Taylor series for e^x | 5× EASY, 1× MEDIUM (Explain) | 5 train, 1 valid |
| Fourier transform | 5× MEDIUM, 1× EASY | 5 train, 1 valid |
| Laplace transform | 5× EASY, 1× MEDIUM (Explain) | 5 train, 1 valid |
| What is a matrix? | 6× EASY | 5 train, 1 valid |
| determinant of [[1,2],[3,4]] | 6× EASY | train |
| inverse of [[1,2],[3,4]] | 5× EASY, 1× MEDIUM | train |
| standard deviation of 1..5 | 6× EASY | train |

No row mentions proof/prove, eigen, or probability.

### Empty cells (all domains)
Zero or near-zero rows in every file: **math-HARD (0)**, math-MEDIUM (≤8, one seed), **facts-MEDIUM/HARD (0)**, **creative-EASY/MEDIUM (0)**, emotional-EASY (≤4), realistic-EASY/HARD (≤7). In old data, coding-HARD is 0. Real-world languages other than English: 0.

---

## Step 3 — Training configuration

| setting | `modal_train.py` (current) | `training_args.bin` (both checkpoints identical) | match |
|---|---|---|---|
| base model | unsloth/tinyllama-bnb-4bit | adapter_config: same | ✔ |
| max_seq_length | 512 (passed to SFTTrainer) | `max_length=1024` (SFTConfig default; the 512 kwarg was not applied) | **✖ (harmless: queries < 100 tokens)** |
| LoRA r / alpha / dropout | 32 / 32 / 0 | adapter_config: 32 / 32 / 0 | ✔ |
| target modules | q,k,v,o,gate,up,down | same in ckpt-500, ckpt-834, final | ✔ |
| batch / grad accum | 8 / 2 (effective 16) | 8 / 2 | ✔ |
| learning rate / schedule | 2e-4 / default | 2e-4 / linear, adamw_torch_fused, wd 0 | ✔ |
| warmup | 5 steps | 5 | ✔ |
| epochs | 6 | 6 (max_steps 834) | ✔ |
| eval / save cadence | every 50 steps / every 50 steps | 50 / 50 | ✔ |
| save_total_limit | 2 | 2 | ✔ |
| metric_for_best_model | "accuracy", greater_is_better | same | ✔ |
| precision | bf16 | bf16 | ✔ |
| loss masking | — | `completion_only_loss=None`, `assistant_only_loss=False`, plain `text` field → **loss on every token** | — |
| seed | — | 42 | — |
| **train data actually used** | `/data/train.jsonl` (assumed = current 3,628) | **834 steps ⇒ ~2,223 balanced rows ⇒ the old 1,890-row train split** | **✖ critical** |
| **eval data actually used** | `/data/valid.jsonl` (assumed = current 404) | **eval_samples_per_second × runtime = 210.0 at every eval (27 batches)** | **✖ critical** |

**Update 2026-10-11, confirmed directly:** the Modal volume `routejudge-data` still holds the files the run trained on: `train.jsonl` with **1,890** rows (sha256 `efdb2fa8…`) and `valid.jsonl` with **210** rows (sha256 `538ae0ca…`). The local v2 `train.jsonl` (3,628 rows, `93d24131…`) was never uploaded.

**Evidence for the data mismatch.** Re-running `validate_data.py`'s split on the current train_data.jsonl gives 1,890 train rows (MEDIUM 741) and 210 valid rows. Balancing gives 3 × 741 = 2,223 rows → 278 batches → 139 optimizer steps per epoch × 6 = **834**, which matches `max_steps` exactly. The current train.jsonl would give 3 × 1,488 = 4,464 rows → **1,674 steps**. Checkpoint epoch 1.0072 at step 140 also confirms 139 steps per epoch. Conclusion: **the v2 model was trained on v1 data**, and the new_data seeds (derivatives, capitals, story templates) never reached it. The docstring's "Trains the model on 2,684 examples" is also stale.

### Specific checks
1. **LabelAccuracyCallback** takes 20 per label (60 total), drawn from the validation set after `random.seed(42)`. The prompt is the bare training format, with no system prompt and no `<query>` tags. In the run it sampled from the 210-row old valid set, and **all 210 are wrapper paraphrases of training rows**.
2. **eval_accuracy and checkpoint selection.** The callback writes `metrics["eval_accuracy"]`, and Trainer prefixes `metric_for_best_model="accuracy"` to `eval_accuracy`, so selection **did** use it: `best_metric = 0.9333` (= 56/60) at `best_global_step 500`. But Trainer logs metrics *before* `on_evaluate` fires, so **eval_accuracy appears nowhere in `log_history`**. The accuracy curve is lost. We only know steps 50–450 were < 0.9333 and steps 550–800 were ≤ 0.9333. Ties don't replace the best, so step 500 is "first to reach 56/60", not necessarily "uniquely best".
3. **Loss covers all tokens.** About 15–30 query tokens versus about 1–3 label tokens per row means `eval_loss` mostly measures how well the model predicts the *query text*. Valid queries are paraphrases of train queries, so `eval_loss` says almost nothing about label quality.
4. **Oversampling** runs after the split, inside training, on train only, so the duplicates stay in train. `divmod(max, n)` gives repeats = 1 plus a random remainder. In the actual run (old data: MEDIUM 741 / EASY 700 / HARD 449), **292 of 449 HARD rows appear twice** and the other 157 once; 41 EASY rows appear twice. With the current data it would be 575 of 913 HARD rows twice. HARD is never repeated more than 2×.
5. **training_args.bin vs code:** identical except `max_length` (1024 vs 512). The checkpoints' training config matches the script; the *data* does not.
6. **adapter_config.json** for checkpoint-500, checkpoint-834, and final/: identical (r 32, alpha 32, dropout 0, 7 target modules, peft 0.19.1).

---

## Step 4 — Metrics and checkpoints

| step | epoch | train loss | eval loss |
|---|---|---|---|
| 50 | 0.36 | 0.563 | 0.556 |
| 100 | 0.72 | 0.443 | 0.459 |
| 150 | 1.08 | 0.400 | 0.411 |
| 200 | 1.44 | 0.362 | 0.393 |
| 250 | 1.80 | 0.370 | 0.377 |
| 300 | 2.16 | 0.345 | 0.375 |
| 350 | 2.52 | 0.352 | 0.367 |
| 400 | 2.88 | 0.352 | 0.369 |
| 450 | 3.24 | 0.348 | 0.365 |
| **500** | 3.60 | 0.339 | 0.354 ← selected (acc 0.9333) |
| 550 | 3.96 | 0.335 | 0.354 |
| 600 | 4.32 | 0.333 | 0.359 |
| 650 | 4.68 | 0.332 | 0.350 |
| 700 | 5.04 | 0.322 | 0.347 |
| 750 | 5.40 | 0.324 | 0.351 |
| 800 | 5.76 | 0.321 | **0.346 (lowest)** |
| 830 | 5.97 | 0.320 | — (no eval at 834) |

eval_accuracy: never logged (see Step 3.2). best_metric 0.9333, best_model_checkpoint `/models/tinyllama-router/checkpoint-500`, best_global_step 500.

**Verdict: plateau, not overfitting.** Eval loss falls quickly until about epoch 2 (0.556 → 0.375), then drifts to 0.346 by step 800. The final train/eval gap is about 0.025. Because eval rows are paraphrases of train rows, this gap can't show overfitting to the *task*. The model can memorize seeds and still look "not overfit". The training settings are not the problem; the measurement is.

**Checkpoint identity:** final/ adapter SHA-256 = checkpoint-500 ✔ (load_best_model_at_end worked). For **merged/**, `config.json` says `torch_dtype: bfloat16` and carries `unsloth_version 2025.11.1`. So it came from `save_pretrained_merged` in `train_model()`, **not** from `remerge_model()` (which would write fp16 and no unsloth tag), even though the code comment says the Unsloth merge was buggy. I tried to verify merged = base + ckpt-500 delta with a weight test. It was **inconclusive**: LoRA deltas (~1.6e-4) are below bf16 resolution at these magnitudes, and the fp16 base isn't cached locally. The deployed Ollama blob's lineage to merged/ is also unverified.

**Never logged anywhere:** per-class accuracy or F1 during training, the confusion matrix, the per-category accuracy, the accuracy curve itself, accuracy on unseen seeds or unseen domains, accuracy through the real serving path, any non-English evaluation, and how often the model emits an invalid label (the MEDIUM fallback).

---

## Step 5 — Notebooks

`.ipynb_checkpoints/` copies of 01 and 02 are 72-byte empty notebooks, so they are not meaningful.

**01_data_exploration.ipynb.** Reads train_data.jsonl (the 2,100-row v1 file) and writes `data/dataset/summary.json`. No model calls. It profiles labels (MEDIUM 829 / EASY 772 / HARD 499) and finds 18 duplicate rows from 18 queries (creative/trick dup seeds). It removes them *in memory* (→ 2,082: MEDIUM 825 / EASY 772 / HARD 485). Category × label output: coding 76/0/224 (E/H/M), creative 0/288/0, emotional 4/62/234, facts 300/0/0, math 300/0/0, realistic 1/3/296, trick 91/132/71. Mean length is 41 chars (EASY 37, HARD 41, MEDIUM 45). The notebook's own markdown predicted "math, facts" would be EASY and "creative" HARD, and it treats this as the intended pattern.

**02_model_evaluation.ipynb.ipynb.** Evaluates **V1** (`tinyllama-router`) through `ollama.chat` with a user message only, so Modelfile SYSTEM is present in the request but unused by a template like v2's. Data is a 210-row valid.jsonl (an older split). Output: accuracy **79.05%**; EASY P/R/F1 0.941/0.623/0.750 (n=77); MEDIUM 0.675/1.000/0.806 (n=83); HARD 0.972/0.700/0.814 (n=50). Macro F1 0.790, weighted F1 0.787, latency 168.7 ms average (149 ms warm, 1,526 ms cold). The confusion matrix, classification report, error analysis, and base-model comparison cells have **no saved output**. `data/evaluation_results.json` would be written but isn't on disk. Contradictions:
- Docstrings say "298 examples" but output shows 210.
- The 210-row valid label mix (77/83/50) matches neither stats.json (81/84/45) nor my reconstruction of validate_data.py's split (72/88/50). There were at least three versions of the old valid set.

**03_generate_additional_data.ipynb.** Calls OpenAI gpt-4o-mini and writes new_data.jsonl, train_data_combined.jsonl, train.jsonl, and valid.jsonl (see Step 1). Outputs:
- new_data: EASY 632 (30.0%) / MEDIUM 880 (41.8%) / HARD 594 (28.2%); math 306, others 300.
- combined: 4,206 → 4,032; EASY 1,367 (33.9%) / MEDIUM 1,631 (40.5%) / HARD 1,034 (25.6%).
- split: train 3,628 (HARD 913 / MEDIUM 1,488 / EASY 1,227), valid 404 (EASY 140 / HARD 121 / MEDIUM 143).
- "✅ No overlap" (exact strings only).

Its own sample printout shows the damage: "Help me what is the capital of italy?", "Please What is a vector?", "Tell me about write a story about a necklace…".

**04_evaluate_v2.ipynb.** Runs V1 vs V2 through `ollama.chat`, user message only, on the **current 404-row valid.jsonl, which is leaked**. Output:
- Accuracy V1 **70.79%** and V2 **86.88%**; latency 158 / 161 ms.
- V2 per-class P/R/F1: EASY 0.984/0.900/0.940, MEDIUM 0.760/0.951/0.845, HARD 0.918/0.736/0.817.
- V1: EASY 0.954/0.593/0.731, MEDIUM 0.560/0.979/0.712, HARD 0.940/0.521/0.670.
- Errors V1 118 vs V2 53. V2's top errors: HARD→MEDIUM 30, EASY→MEDIUM 13, MEDIUM→HARD 7. V2 fixed 77 of V1's errors.
- The confusion-matrix figure is an image only.

Labels say "V2 (Improved, ~4,800 examples)", but per Step 3 V2 trained on about 1,890 unique rows.

**Contradictions:**
- **Trainer 93.3% vs notebook 04's 86.9%.** Different eval sets (60 of old 210 vs 404 new), different prompt (bare vs Modelfile template), different parsing.
- **Notebook 04's 86.9% includes new_data seeds V2 never trained on,** yet those seeds still share the category shortcut. That is how it can score 87% without having seen them.
- V2 has **no** reported number on held-out *seeds* or real queries.

---

## Step 6 — Training vs serving

| | exact text the model sees |
|---|---|
| **Training** (`format_example`) | `### Query:\n{query}\n\n### Label:\n{LABEL}` plus EOS (TRL default), loss on everything, no system prompt |
| **Training-time eval callback** | `### Query:\n{query}\n\n### Label:\n` → generate 5 tokens, regex for the first EASY/MEDIUM/HARD |
| **Ollama Modelfile-v2** (deployed copy identical, verified with `ollama show`) | TEMPLATE `### Query:\n{{ .Prompt }}\n\n### Label:\n`; SYSTEM = old rubric (*"EASY: Simple facts, basic math…"*); stops `###`, `\n`, `" "`, `.`, `,`; temperature 0; num_predict 5 |
| **Backend** (`classifier_service.py`) | `ollama.chat` with system=`CLASSIFIER_SYSTEM_PROMPT` and user=`<query>\n{query}\n</query>`, num_predict 5 |
| **What actually renders** | `### Query:\n<query>\n{query}\n</query>\n\n### Label:\n` |

What follows from this:
- **System prompts never reach the model.** The template has no `{{ .System }}`. The backend's system message replaces the Modelfile SYSTEM in the request and is then dropped by the template. Test: a system message saying *"Always answer with the word BANANA"* returned the same outputs as the real prompt on 5/5 queries. **So the Modelfile's "basic math = EASY" rubric is not re-teaching anything at inference.** The math = EASY behavior is learned from data. (If someone later adds `{{ .System }}`, that rubric *would* start re-teaching the bias, and the model was never trained with a system prompt anyway.)
- **The `<query>` tags are a real train/serve mismatch.** In raw tests they changed the output formatting (e.g. "HARDLY KNOWING" became "HARD"), but not the label on the 5 test queries.
- **The `\n` stop does not work.** Every chat output contains newlines (`'EASY\n\n'`, `'MEDIUM\nH'`, `'HARD\n\n##'`). The stop appears to be stored as the literal two-character string backslash-n. The `" "` stop *does* fire ("HARDLY KNOWING" → "HARDLY"). In practice `num_predict 5` does the truncating.
- **The model doesn't stop cleanly after the label.** Raw outputs continue with `EASY:\nMEDIUM`, `MEDIUM HARD`, `HARDLY KNOWING`, which suggests EOS after the label was weakly learned.
- **Parsing:** `.strip().upper()`, then the *first of EASY, MEDIUM, HARD (in that order) that appears as a substring*.
  - That order biases toward EASY: `'MEDIUM\nEASY'` → EASY.
  - Substrings count: `"HARDLY"` → HARD.
- **Confidence is a constant:** 0.85 for any valid label, 0.70 for the fallback, 0.50 on error. *(Corrected 2026-10-12: an earlier version said `router_service.py` compares this constant against its thresholds. It doesn't: the RAG override thresholds use RAG's own confidence. The classifier's confidence is only passed through to the API response, so the constant was misleading output, not broken routing logic. Fixed in the serving phase: it is now the model's probability for its label.)*
- **Invalid output** → MEDIUM at 0.70 with a warning log. **Exception** → MEDIUM at 0.50, latency 0.

---

## Step 7 — Reality check

### query_history (32 rows, 13 rated; all 13 ratings = 5)

Gold labels are mine (reasoning depth). ↓ = routed too cheap, ↑ = too expensive.

| id | query (truncated) | pred | model_used | rating | gold | |
|---|---|---|---|---|---|---|
| 1 | Write a Python function to reverse a string | MEDIUM | qwen2.5:3b | – | MEDIUM | ✔ |
| 2 | What is the capital of France? | EASY | tinyllama | – | EASY | ✔ |
| 3 | Write a Python function to reverse a linked list | MEDIUM | qwen2.5:3b | – | MEDIUM | ✔ |
| 4 | (same) | MEDIUM | qwen2.5:3b | – | MEDIUM | ✔ |
| 8 | Quanto é 2 + 5 | MEDIUM | qwen2.5:3b | – | EASY | ↑ |
| 9 | Qual a capital da França? | EASY | tinyllama | 5 | EASY | ✔ |
| 10 | Escreva um poema sobre o mundo | HARD | gpt-4 | 5 | MEDIUM | ↑ |
| 11 | me diga quanto é 2 + 2 | EASY | tinyllama | 5 | EASY | ✔ |
| 12 | quantos planetas temos no sistema solar | EASY | tinyllama | 5 | EASY | ✔ |
| 13 | quem é maior, o Sol ou Marte? | EASY | tinyllama | 5 | EASY | ✔ |
| 14 | Como fazer um risoto? | MEDIUM | qwen2.5:3b | – | MEDIUM | ✔ |
| 15 | (historian) confidant of Pedro Álvares Cabral | MEDIUM | gpt-4* | 5 | MEDIUM | ✔ |
| 16 | fale sobre a teoria da relatividade | MEDIUM | gpt-4* | 5 | MEDIUM | ✔ |
| 37 | best Linux distro for Docker | MEDIUM | qwen2.5:3b | – | MEDIUM | ✔ |
| 38 | me diga um poema de Drummond | HARD | gpt-4 | 5 | MEDIUM | ↑ |
| 39 | quantas patas um gato tem? | EASY | tinyllama | 5 | EASY | ✔ |
| 40 | China GDP growth statistics 2000–2020 | EASY | tinyllama | 5 | MEDIUM | ↓ |
| 41 | philosophical analysis of Macbeth | HARD | gpt-4 | 5 | HARD | ✔ |
| 42 | solve e^x = x³+10x+20 | EASY | tinyllama | – | HARD | ↓ |
| 43 | ∫₀ˣ sin(t²)/t dt + ln\|Γ(x+1)\| = x³e^(−x²): domain, number of roots… | EASY | tinyllama | – | HARD | ↓ |
| 44 | write any Python function | MEDIUM | qwen2.5:3b | – | MEDIUM | ✔ |
| 45 | write a chapter of a quantum physics book | MEDIUM | gpt-4* | 5 | HARD | ↓ |
| 46 | how many colors on the French flag? | EASY | tinyllama | 5 | EASY | ✔ |
| 47 | 12-coin counterfeit puzzle | EASY | tinyllama | – | HARD | ↓ |
| 48 | João has 15 apples, gives 40% | EASY | tinyllama | – | EASY | ✔ |
| 49 | all A are B, no B is C — can an A be C? | EASY | tinyllama | – | MEDIUM | ↓ |
| 50 | train 300 km in 4 h, average speed | EASY | tinyllama | – | EASY | ✔ |
| 51 | three statements, one true — who is the culprit? | MEDIUM | gpt-4* | – | HARD | ↓ |
| 52 | five people, epistemically possible worlds | HARD | gpt-4 | – | HARD | ✔ |
| 53 | prove/refute: transitive+symmetric ⇒ equivalence | MEDIUM | gpt-4* | – | HARD | ↓ |
| 54 | x^x = 1000x^10, rigorous proof | MEDIUM | qwen2.5:3b | – | HARD | ↓ |
| 55 | x^x = e^(x²−3x+2), rigorous | MEDIUM | qwen2.5:3b | – | HARD | ↓ |

\* MEDIUM routed to gpt-4: the RAG override in `router_service.py` (MEDIUM bar = 0.6), not the classifier.

- **Agreement: 19/32 = 59.4%.** Of the 13 misses, **10 were routed too cheap** and 3 too expensive. Every HARD math or logic query except one went to EASY or MEDIUM. Four went to `tinyllama` (42, 43, 47, 49).
- **No low ratings exist.** All 13 ratings are 5 and every too-cheap row is unrated, so `user_rating` currently has **no signal**. It also feeds RAG, which then reinforces whatever was rated.
- **About 26 of 32 queries are Portuguese.** The training data contains zero non-English rows.

### Probes through the real backend path (`classify_query`, local Ollama, read-only)

| type | query | gold | pred | raw output |
|---|---|---|---|---|
| hard math | Evaluate ∫x²eˣdx by integration by parts | HARD | EASY ✖ | `EASY\n\n` |
| hard math | Prove there are infinitely many primes | HARD | EASY ✖ | `EASY\n\n` |
| hard math | Eigenvalues of [[2,1],[1,3]], explain steps | HARD | MEDIUM ✖ | `MEDIUM\n\n` |
| math | lim (sin x)/x as x→0, show derivation | MEDIUM | EASY ✖ | `EASY\nME` |
| easy creative | Two-line rhyme about a cat | EASY | HARD ✖ | `HARD\n\n##` |
| easy creative | Name for my goldfish | EASY | EASY ✔ | `EASY\n\n` |
| hard facts | Compare causes of WWI and WWII, which mattered most | HARD | EASY ✖ | `EASY\n\n` |
| hard facts | How CRISPR-Cas9 edits DNA + ethics | HARD | MEDIUM ✖ | `MEDIUM\n\n` |
| easy coding | Print hello world in Python | EASY | MEDIUM ✖ | `MEDIUM\n\n` |
| easy coding | What does len() do? | EASY | MEDIUM ✖ | `MEDIUM\n\n` |
| multi-step | Plan my morning (flight, school drop-off, security) | HARD | MEDIUM ✖ | `MEDIUM\n\n` |
| multi-step | Three-person liar puzzle | HARD | EASY ✖ | `EASY\n\n` |
| multi-step | Library DB schema with trade-offs | HARD | MEDIUM ✖ | `MEDIUM\nH` |
| easy facts | Capital of France | EASY | EASY ✔ | `EASY\n\n` |
| medium | Summarize Romeo and Juliet in 3 sentences | MEDIUM | HARD ✖ | `HARD\n\n##` |

**2/15 correct (13%).** Each failure matches its topic's majority label: math/facts/puzzle → EASY, coding/planning/schema → MEDIUM, anything "write" or literary → HARD. The model is a topic classifier.

---

## Confirmed / Refuted / New findings

| hypothesis (from Context) | verdict | evidence |
|---|---|---|
| The cause is the labels, not the training settings | **Confirmed, with an amendment** | Training config is sane and plateaued. Labels follow topic. But the deployed model also **wasn't trained on the v2 data**, so "the v2 data fix didn't work" was never actually tested. |
| Teacher prompt says "EASY: … basic math" | **Confirmed** | Identical rubric in generate_data.py, notebook 03, and Modelfile-v2. It is topic-based for all domains (creative = HARD, coding = MEDIUM, facts = EASY). |
| Math seeds are nearly all arithmetic | **Confirmed (old) / partly refuted (new)** | Old: 50/50 arithmetic. New: 51 seeds include calculus and linear-algebra *recall* ("What is the derivative of x^2?"), which the teacher labeled EASY. Many are arguably EASY by depth. No genuinely hard math exists anywhere. |
| facts 100% EASY, creative 100% HARD, math 99% EASY, realistic 98% MEDIUM | **Confirmed** (train: 100 / 100 / 98.7 / 98.1%) | Category-majority baseline is 84.3% on train and 82.2% on valid. |
| Every valid row is a reworded copy of a train row | **Confirmed** | 404/404 normalized; old split 210/210. |
| The 93.3% can't detect the shortcut | **Confirmed, stronger** | 93.3% = 56/60 on old-split paraphrases. A model-free lookup also gets 93.3% on the current valid set. |
| The Modelfile SYSTEM prompt re-teaches math = EASY at inference | **Refuted** | The template drops all system prompts (BANANA test). |

**New findings:**
1. v2 checkpoints were trained on the v1 split (834 steps, 210 eval rows). new_data never reached the model.
2. eval_accuracy was used for selection but never logged. The accuracy curve is unrecoverable.
3. The backend's `<query>` tags are a train/serve mismatch, and both system prompts are dead text.
4. The `\n` stop is broken. Output isn't EOS-terminated. The parser prefers EASY on mixed output.
5. Confidence is a hardcoded 0.85, reported identically for every query. *(Corrected: it does not affect the RAG thresholds, which use RAG's own confidence.)*
6. 49% of rows are ungrammatical. Wrappers shift labels (mostly HARD→MEDIUM) and leak category.
7. 17% of seeds have conflicting labels. The teacher is about 5% non-deterministic at temperature 0.
8. Real traffic is mostly Portuguese; training is 100% English.
9. User ratings are all 5, so there is no feedback signal, and RAG overrides lean on it anyway.
10. merged/ is a bf16 Unsloth merge, contradicting the comment that the Unsloth merge path was abandoned. Its identity to final/ is unverified.

---

## Ranked risks the retune must handle

1. **[data]** Labels encode topic instead of reasoning depth in *every* domain. The rubric needs to change from topic-based to depth-based, with a single written definition that the teacher, the human spot-check, and the eval all share.
2. **[eval]** No held-out evaluation exists. The split must be **grouped by seed**, plus an independent hand-written or external test set covering all domains × all three labels, plus Portuguese. Report per-class and per-category metrics and the confusion matrix.
3. **[data]** Empty cells in the domain × label grid (hard math, hard/analytic facts, easy/medium creative, easy coding, hard non-math multi-step). Without them, any model will learn topic.
4. **[training]** Data provenance. Make the run verifiably use the intended files: log row counts and file hashes inside the Modal job, and check the expected step count.
5. **[serving]** The prompt the model sees must equal the training prompt: the `<query>` tags, the dead system prompts, and the presence or absence of `{{ .System }}` all need to line up.
6. **[data]** The paraphrase wrappers are ungrammatical, shift labels, and leak category. Real paraphrase diversity (or none) is needed.
7. **[data]** Language coverage: production traffic is Portuguese.
8. **[eval]** Model selection relies on a 60-sample, unlogged metric. It needs a larger held-out label-accuracy metric and it must be logged.
9. **[training]** Loss covers the query tokens, so eval_loss can't be used as a signal for label quality. Label-only loss or label-only accuracy is needed.
10. **[data]** Teacher noise: about 5% non-deterministic, and 17% of seeds have conflicting labels. Needs consensus or multi-sample labeling and conflict resolution.
11. **[serving]** Output handling: the broken `\n` stop, missing EOS, EASY-first substring parsing, and constant confidence (misleading API output; corrected: it does not affect RAG gating).
12. **[serving]** Feedback loop: ratings are all 5, unrated misroutes are invisible, and RAG trusts the ratings.
13. **[serving]** Unverified artifact chain from final/ → merged/ → Ollama blob.

---

## 9. Candidate external data sources (all domains)

Added at your request. These datasets carry a **built-in difficulty or complexity signal**, so labels don't depend only on a topic-based teacher. Licenses and access terms must be checked before use. Nothing has been downloaded.

| domain | source | difficulty signal | fills which cell |
|---|---|---|---|
| math | **MATH** (Hendrycks et al.) | Levels 1–5, 7 subjects | hard/medium math |
| math | **GSM8K** | grade-school multi-step word problems | MEDIUM math, multi-step |
| math | MathQA, AQuA-RAT; **AMC/AIME/olympiad** sets | competition tiers | HARD math |
| science/facts | **ARC** | built-in *Easy* vs *Challenge* split | EASY vs MEDIUM/HARD facts |
| facts, multi-hop | **HotpotQA** | `level`: easy / medium / hard; multi-hop | HARD facts |
| facts, implicit reasoning | **StrategyQA** | needs implicit multi-step decomposition | HARD in non-math wording |
| simple facts | **Natural Questions**, **TriviaQA**, **SQuAD** | single-hop recall | EASY facts (non-template) |
| broad knowledge | **MMLU / MMLU-Pro** | 57 subjects; difficulty can be derived from model accuracy per item | all domains |
| expert reasoning | **GPQA** (gated), **BIG-Bench Hard** | expert-level / known-hard tasks | HARD |
| coding | **APPS** | *introductory / interview / competition* | EASY/MEDIUM/HARD coding |
| coding | **MBPP**, **HumanEval** (easy), **CodeContests** (ratings) | rated problems | coding all tiers |
| general instructions | **Dolly-15k** (CC BY-SA) | task type: closed QA, brainstorming, creative writing, summarization, classification | easy/medium creative, summarization |
| creative | **WritingPrompts** | long-form stories | HARD creative (contrast with short rhymes, names) |
| real user traffic | **LMSYS-Chat-1M**, **WildChat** (agreement-gated; multilingual including Portuguese) | real distribution; can be labeled | realism + Portuguese |
| router-specific | **RouteLLM** (LMSYS Arena preference data), **RouterBench** | which model tier succeeded per prompt | labels tied to actual routing outcomes |
| Portuguese | Portuguese splits of the above (WildChat, multilingual MMLU, translated GSM8K), plus your own query_history | — | Portuguese |

A labeling approach to discuss (not decided): label each query by **whether the cheap tier actually answers it correctly** (outcome-based). Concretely: run tinyllama, then qwen2.5:3b, then the top model, and judge each answer against the reference. Use the teacher rubric only as a tie-breaker. Datasets with reference answers (MATH, GSM8K, ARC, HotpotQA, APPS) make this possible.

---

## Open questions for you

1. **Git:** may I `git init` now, so later phases have diffs instead of only backups?
2. **What does the Modal volume `routejudge-data` hold today?** Step 3 says the old 1,890/210 files. Can you confirm with `modal volume ls`, or let me check read-only next phase?
3. **Label definition:** should labels mean *reasoning depth* (as used here) or *which tier answers it correctly* (outcome-based)? They diverge for things like "recite a Drummond poem", where depth is low but the cheap model can't do it.
4. **Languages:** should the retune cover Portuguese as a first-class language (most real traffic)? Any others?
5. **Data sources:** which datasets from Section 9 can you get access to? LMSYS-Chat-1M, WildChat, and GPQA need agreements. Are there licensing constraints (commercial vs portfolio use)?
6. **Labeling budget:** how much teacher-API spend and how much human spot-check time is acceptable?
7. **Model choice:** stay with TinyLlama 1.1B, or is a small multilingual base (or an encoder classifier) in scope? This matters given the Portuguese traffic.
8. **Serving changes:** the backend has a confirm-before-edit rule. Should Modelfile/template/parsing fixes be planned in the same phase as retraining or separately?
9. **Ratings:** can the UI collect low ratings (or "wrong tier" feedback)? With all 5s, the feedback loop is blind.

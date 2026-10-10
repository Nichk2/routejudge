# Experiments — run ledger

Every evaluation or training run of the classifier leaves one JSON record in `runs/`. Records are append-only: a run is never edited or overwritten, so the history of the retune stays verifiable.

## What a record pins

| field | content |
|---|---|
| `run_id`, `kind`, `created_at` | `YYYYMMDD-HHMMSS_<eval|train>_<name>` |
| `git` | commit hash, plus whether the tree had uncommitted changes |
| `model` | name, base model, adapter hash, how it was served (Ollama template, prompt format) |
| `data` | each file used: path, SHA-256, row count |
| `config` | training hyperparameters (train runs) |
| `compute` | provider, GPU, minutes, estimated cost |
| `metrics` | see below |
| `notes` | free text |

## Metrics (same for every run, from `ledger.compute_metrics`)

- `accuracy`, `macro_f1`, `per_class` precision / recall / F1
- `confusion`: rows are gold labels, columns are predictions
- `under_routing_rate`: predicted a cheaper tier than the gold label (wrong answers for users)
- `over_routing_rate`: predicted a more expensive tier (wasted cost)
- `by_domain`, `by_language`: accuracy per group
- `pred_distribution`, `invalid_output_rate`, `latency_ms` (p50 / p95)

All runs are scored on the same frozen eval set, so their numbers are directly comparable. The labels follow `docs/labeling_rubric.md`.

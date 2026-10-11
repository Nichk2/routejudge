"""
Run ledger for the classifier retune.

Every training or evaluation run writes one JSON record to experiments/runs/.
Each record pins the exact data (SHA-256), config, model and git commit, so
every number on the dashboard traces back to what produced it.

Why this exists: the pre-retune audit (analysis/retune_audit.md) found that
the deployed v2 model had been trained on different files than the ones on
disk, and nobody could tell from the artifacts. Hashing the data inside every
run record makes that kind of mismatch visible immediately.

Typical use from an eval script:

    from experiments.ledger import compute_metrics, data_ref, new_run, write_run

    run = new_run("eval", "baseline-tinyllama-v2", model={...})
    run["data"]["eval"] = data_ref("eval/gold_v1.jsonl")
    run["metrics"] = compute_metrics(rows)   # rows: see compute_metrics
    write_run(run)
"""

import hashlib
import json
import statistics
import subprocess
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS_DIR = ROOT / "experiments" / "runs"
LABELS = ["EASY", "MEDIUM", "HARD"]
# Labels are ordered tiers (cheap -> expensive model), so "too low" and
# "too high" predictions can be told apart for the routing metrics below.
TIER = {label: i for i, label in enumerate(LABELS)}
# Bump when the record layout changes, so the dashboard can read old runs.
SCHEMA_VERSION = 1


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def data_ref(path) -> dict:
    """Pin a data file by path, hash and row count."""
    path = Path(path)
    with open(path, "rb") as f:
        rows = sum(1 for line in f if line.strip())
    return {"path": str(path.resolve().relative_to(ROOT)), "sha256": sha256_file(path), "rows": rows}


def git_state() -> dict:
    # "dirty" flags runs made with uncommitted code, whose exact code can't be
    # recovered from the commit hash alone.
    def git(*args):
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return {"commit": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))}


def new_run(kind: str, name: str, model: dict, config: dict = None, notes: str = "") -> dict:
    """Start a run record.

    kind: "eval" (score a classifier), "train" (a training run),
    "tier_check" (answering models tested on eval items, Phase 4) or
    "label" (teacher model labeling training data, Phase 5b).
    """
    if kind not in ("eval", "train", "tier_check", "label"):
        raise ValueError(f"kind must be 'eval', 'train', 'tier_check' or 'label', got {kind!r}")
    now = datetime.now(timezone.utc)
    return {
        "schema_version": SCHEMA_VERSION,
        "run_id": f"{now:%Y%m%d-%H%M%S}_{kind}_{name}",
        "kind": kind,
        "created_at": now.isoformat(timespec="seconds"),
        "git": git_state(),
        "model": model,
        "data": {},
        "config": config,
        "compute": None,
        "metrics": None,
        "notes": notes,
    }


# Metrics are computed by hand instead of with scikit-learn so this module has
# no dependencies and runs anywhere (laptop, Modal container, notebook).
def _prf(gold, pred, label):
    """Precision, recall and F1 for one label, treating it as one-vs-rest."""
    tp = sum(g == label and p == label for g, p in zip(gold, pred))
    fp = sum(g != label and p == label for g, p in zip(gold, pred))
    fn = sum(g == label and p != label for g, p in zip(gold, pred))
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4), "support": tp + fn}


def _group_accuracy(rows, key):
    groups = defaultdict(list)
    for r in rows:
        groups[r.get(key, "unknown")].append(r["gold"] == r["pred"])
    return {k: {"n": len(v), "accuracy": round(sum(v) / len(v), 4)} for k, v in sorted(groups.items())}


def compute_metrics(rows: list) -> dict:
    """
    rows: one dict per eval item with
        gold, pred      EASY|MEDIUM|HARD (pred already parsed; use MEDIUM-fallback upstream if needed)
        domain, language
        valid           optional bool, False if the raw output had no recognizable label
        latency_ms      optional float
    """
    if not rows:
        raise ValueError("no rows to score")
    gold = [r["gold"] for r in rows]
    pred = [r["pred"] for r in rows]
    n = len(rows)
    per_class = {label: _prf(gold, pred, label) for label in LABELS}
    under = sum(TIER[p] < TIER[g] for g, p in zip(gold, pred))
    over = sum(TIER[p] > TIER[g] for g, p in zip(gold, pred))
    latencies = [r["latency_ms"] for r in rows if r.get("latency_ms") is not None]

    # Per-class, per-domain and per-language numbers are the ones the old
    # pipeline never logged; a single accuracy figure hid the category shortcut.
    metrics = {
        "n": n,
        "accuracy": round(sum(g == p for g, p in zip(gold, pred)) / n, 4),
        "macro_f1": round(sum(c["f1"] for c in per_class.values()) / len(LABELS), 4),
        "per_class": per_class,
        "confusion": {
            "labels": LABELS,
            "rows_are": "gold",
            "matrix": [[sum(g == gl and p == pl for g, p in zip(gold, pred)) for pl in LABELS] for gl in LABELS],
        },
        # Routing-specific: under-routing sends a query to too cheap a model
        # (quality loss), over-routing to too expensive a model (cost loss).
        "under_routing_rate": round(under / n, 4),
        "over_routing_rate": round(over / n, 4),
        "by_domain": _group_accuracy(rows, "domain"),
        "by_language": _group_accuracy(rows, "language"),
        "pred_distribution": dict(Counter(pred)),
        "invalid_output_rate": round(sum(r.get("valid") is False for r in rows) / n, 4),
    }
    if latencies:
        latencies.sort()
        metrics["latency_ms"] = {
            "p50": round(statistics.median(latencies), 1),
            "p95": round(latencies[min(len(latencies) - 1, int(0.95 * len(latencies)))], 1),
        }
    return metrics


def write_run(run: dict) -> Path:
    """Write the record to experiments/runs/<run_id>.json; never overwrites.

    Append-only on purpose: a bad run stays in the history (with notes) rather
    than being replaced, so the evolution of the project remains verifiable.
    """
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    path = RUNS_DIR / f"{run['run_id']}.json"
    if path.exists():
        raise FileExistsError(path)
    path.write_text(json.dumps(run, indent=2, ensure_ascii=False) + "\n")
    return path


def load_runs() -> list:
    return [json.loads(p.read_text()) for p in sorted(RUNS_DIR.glob("*.json"))]

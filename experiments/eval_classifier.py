"""
Score a classifier served by Ollama on the frozen eval set, through the real
backend code path, and record the result in the run ledger.

Usage (repo root, project venv, Ollama running):
    venv/bin/python experiments/eval_classifier.py --model tinyllama-router-v2 --name baseline-v2

Why the backend path: the audit found the model behaves differently in
production than in training (system prompt dropped by the template, <query>
tags added, a broken stop token). Scoring through
backend.services.classifier_service.classify_query measures what users
actually get, not an idealized prompt.

Outputs:
    experiments/runs/<run_id>.json          ledger record (metrics, hashes, model info)
    experiments/predictions/<run_id>.jsonl  one line per item, for error analysis
                                            and the before/after examples on the dashboard
"""

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from experiments.ledger import compute_metrics, data_ref, new_run, write_run  # noqa: E402

GOLD = ROOT / "eval" / "gold_v1.jsonl"
PRED_DIR = ROOT / "experiments" / "predictions"


def ollama_model_info(model: str) -> dict:
    """Record exactly which Ollama build was scored (digest + serving config)."""
    listing = subprocess.run(["ollama", "list"], capture_output=True, text=True).stdout
    digest = next((line.split()[1] for line in listing.splitlines()[1:]
                   if line.split() and line.split()[0] in (model, f"{model}:latest")), None)
    modelfile = subprocess.run(["ollama", "show", model, "--modelfile"],
                               capture_output=True, text=True).stdout
    # Keep the serving-relevant lines only (template, system, parameters), not
    # the generated header comments or the blob path.
    serving = [line for line in modelfile.splitlines() if line and not line.startswith(("#", "FROM"))]
    return {"ollama_digest": digest, "modelfile": "\n".join(serving)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, help="Ollama model name to score")
    parser.add_argument("--name", required=True, help="short run name for the ledger")
    parser.add_argument("--notes", default="")
    parser.add_argument("--limit", type=int, default=None, help="score only the first N items (smoke test; not written to the ledger)")
    args = parser.parse_args()

    # Config reads CLASSIFIER_MODEL at import time, so set it before importing
    # the backend. This lets one script score any model without editing code.
    os.environ["CLASSIFIER_MODEL"] = args.model
    import ollama  # noqa: E402
    from backend.core.prompts import CLASSIFIER_SYSTEM_PROMPT, build_classifier_prompt  # noqa: E402
    from backend.services.classifier_service import classify_query  # noqa: E402

    items = [json.loads(line) for line in open(GOLD)]
    if args.limit:
        items = items[:args.limit]

    # Warm-up call so the first item's latency doesn't include model loading.
    classify_query("warm-up")

    rows, preds = [], []
    for i, item in enumerate(items, 1):
        label, confidence, latency_ms = classify_query(item["query"])
        # classify_query hides the raw text. Repeat the identical request
        # (temperature 0, so same output) to keep it for error analysis.
        raw = ollama.chat(
            model=args.model,
            messages=[{"role": "system", "content": CLASSIFIER_SYSTEM_PROMPT},
                      {"role": "user", "content": build_classifier_prompt(item["query"])}],
            options={"temperature": 0.0, "num_predict": 5},
        )["message"]["content"]
        # The backend returns 0.85 for a recognized label, 0.70 for the
        # MEDIUM fallback on unrecognized output, 0.50 on errors.
        valid = confidence == 0.85
        rows.append({"gold": item["label"], "pred": label, "domain": item["domain"],
                     "language": item["language"], "latency_ms": latency_ms, "valid": valid})
        preds.append({"eval_id": item["eval_id"], "gold": item["label"], "pred": label,
                      "raw_output": raw, "valid": valid, "latency_ms": round(latency_ms, 1),
                      "language": item["language"], "domain": item["domain"], "query": item["query"]})
        if i % 50 == 0:
            print(f"  {i}/{len(items)}")

    metrics = compute_metrics(rows)
    print(json.dumps({k: metrics[k] for k in ("n", "accuracy", "macro_f1", "under_routing_rate",
                                               "over_routing_rate", "invalid_output_rate")}, indent=1))
    if args.limit:
        print("smoke test only: nothing written")
        return

    run = new_run("eval", args.name, model={"name": args.model, "served_by": "ollama",
                                            "scored_via": "backend.services.classifier_service.classify_query",
                                            **ollama_model_info(args.model)},
                  notes=args.notes)
    run["data"]["eval"] = data_ref(GOLD)
    run["compute"] = {"provider": "local", "machine": "MacBook (Apple M3, 8 GB)", "cost_usd": 0}
    run["metrics"] = metrics
    path = write_run(run)

    PRED_DIR.mkdir(parents=True, exist_ok=True)
    with open(PRED_DIR / f"{run['run_id']}.jsonl", "w") as f:
        for p in preds:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    print(f"ledger: {path.relative_to(ROOT)}")


if __name__ == "__main__":
    t0 = time.time()
    main()
    print(f"done in {time.time() - t0:.0f}s")

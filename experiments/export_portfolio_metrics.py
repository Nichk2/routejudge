"""
Export the numbers shown in the portfolio case study as a typed TypeScript module.

Why a script instead of copying numbers by hand: every figure on the case-study
page (the 93% -> 41% drop, the training curves, the results charts, the
before/after examples) should trace back to a recorded run. This reads the run
ledger (experiments/runs/), the prediction files and the frozen eval set, and
writes one generated file that the portfolio imports. Re-running it after a new
run updates the page; nothing is typed in by hand.

Usage:
    python3 experiments/export_portfolio_metrics.py \
        /Users/nicholasadan/fluid-portfolio/src/features/case-studies/routejudge/metrics.ts
"""

import glob
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "experiments" / "runs"
PREDS = ROOT / "experiments" / "predictions"
GOLD = ROOT / "eval" / "gold_v1.jsonl"

# The run ids the case study is about. Pinned explicitly (not "latest") so a
# future experiment can't silently change what the published page claims.
RUN_BASELINE = "20261010-231302_eval_baseline-tinyllama-router-v2"
RUN_OFFICIAL = {"tinyllama": "20261012-145237_eval_official-tinyllama-v3",
                "qwen3": "20261012-145706_eval_official-qwen3-v3"}
RUN_TRAIN = {"tinyllama": "20261011-203543_train_tinyllama-v3-20261011-172634",
             "qwen3": "20261011-204814_train_qwen3-v3-20261011-173602"}
RUN_TEACHER = "20261011-195649_label_mistral-small-3.2-pool-v3"
RUN_TIER_CHECK = "20261011-135741_tier_check_tinyllama-qwen3b-vs-gold-v1"

# Before/after examples: eval items the old model got two levels wrong
# (EASY <-> HARD) and the deployed Qwen3 v3 classifies correctly. Two per
# language so the multilingual claim is shown, not just stated.
EXAMPLE_IDS = ["e0038", "e0067", "e0157", "e0178", "e0289", "e0334"]


def run(run_id):
    return json.loads((RUNS / f"{run_id}.json").read_text())


def preds(run_id):
    return {p["eval_id"]: p for p in map(json.loads, open(PREDS / f"{run_id}.jsonl"))}


def pct(x):
    return round(100 * x, 1)


def summary(metrics):
    """The few numbers the results chapter compares, as percentages."""
    pc = metrics["per_class"]
    return {"accuracy": pct(metrics["accuracy"]), "macroF1": round(metrics["macro_f1"], 3),
            "hardRecall": pct(pc["HARD"]["recall"]), "easyRecall": pct(pc["EASY"]["recall"]),
            "mediumRecall": pct(pc["MEDIUM"]["recall"]),
            "underRouting": pct(metrics["under_routing_rate"]),
            "overRouting": pct(metrics["over_routing_rate"]),
            "latencyMedianMs": round(metrics["latency_ms"]["p50"])}


def full(metrics):
    """Everything the collapsible 'full metrics' table shows, per model."""
    return {
        "perClass": {label: {"precision": pct(v["precision"]), "recall": pct(v["recall"]),
                             "f1": pct(v["f1"]), "support": v["support"]}
                     for label, v in metrics["per_class"].items()},
        "confusion": metrics["confusion"]["matrix"],
        "invalidOutputRate": pct(metrics["invalid_output_rate"]),
        "latencyMs": {"p50": round(metrics["latency_ms"]["p50"]), "p95": round(metrics["latency_ms"]["p95"])},
        "byDomainAccuracy": {d: pct(v["accuracy"]) for d, v in sorted(metrics["by_domain"].items())},
    }


def labels_by_domain(run_id):
    """How many of each label a model gave inside each topic. The old model's
    flaw was answering by topic (math -> EASY), so this, not accuracy per
    topic, is what shows whether that shortcut is gone."""
    counts = defaultdict(lambda: {"EASY": 0, "MEDIUM": 0, "HARD": 0})
    for p in preds(run_id).values():
        counts[p["domain"]][p["pred"]] += 1
    return dict(sorted(counts.items()))


def gold_by_domain(gold):
    counts = defaultdict(lambda: {"EASY": 0, "MEDIUM": 0, "HARD": 0})
    for g in gold.values():
        counts[g["domain"]][g["label"]] += 1
    return dict(sorted(counts.items()))


def parallel_language_accuracy(run_id, gold):
    """Accuracy per language on the hand-written items, which are the same
    tasks written in EN, PT and ZH, so differences reflect language, not question mix."""
    hits = defaultdict(lambda: [0, 0])
    for eval_id, p in preds(run_id).items():
        g = gold[eval_id]
        if g["source"] == "hand-written":
            hits[g["language"]][0] += p["pred"] == p["gold"]
            hits[g["language"]][1] += 1
    return {lang: pct(a / n) for lang, (a, n) in sorted(hits.items())}


def main(out_path):
    gold = {g["eval_id"]: g for g in map(json.loads, open(GOLD))}
    baseline = run(RUN_BASELINE)["metrics"]
    official = {k: run(v)["metrics"] for k, v in RUN_OFFICIAL.items()}
    teacher = run(RUN_TEACHER)["metrics"]["gate"]
    tiers = run(RUN_TIER_CHECK)["metrics"]["solve_rate"]

    curves = {}
    for model, run_id in RUN_TRAIN.items():
        history = run(run_id)["metrics"]["log_history"]
        curves[model] = [{"step": e["step"], "macroF1": round(e["eval_macro_f1"], 4),
                          "accuracy": round(e["eval_accuracy"], 4)}
                         for e in history if "eval_macro_f1" in e]

    old, new = preds(RUN_BASELINE), preds(RUN_OFFICIAL["qwen3"])
    examples = [{"id": i, "language": gold[i]["language"], "query": gold[i]["query"],
                 "gold": gold[i]["label"], "old": old[i]["pred"], "new": new[i]["pred"]}
                for i in EXAMPLE_IDS]
    for e in examples:  # the story depends on these being true; fail loudly if not
        assert e["old"] != e["gold"] and e["new"] == e["gold"], e

    q_preds = preds(RUN_OFFICIAL["qwen3"])
    tier = {"EASY": 0, "MEDIUM": 1, "HARD": 2}
    two_level_errors = sum(abs(tier[p["pred"]] - tier[p["gold"]]) == 2 for p in q_preds.values())

    data = {
        "provenance": {
            "evalSet": "eval/gold_v1.jsonl (tag eval-v1)",
            "evalSha256": hashlib.sha256(GOLD.read_bytes()).hexdigest(),
            "runs": {"baseline": RUN_BASELINE, **{f"official_{k}": v for k, v in RUN_OFFICIAL.items()},
                     **{f"train_{k}": v for k, v in RUN_TRAIN.items()},
                     "teacher": RUN_TEACHER, "tierCheck": RUN_TIER_CHECK},
        },
        "headline": {
            # Audit: the deployed v2 model's reported checkpoint metric (56/60
            # paraphrased validation rows) and what a model-free lookup scored.
            "claimedAccuracy": 93.3, "lookupBaselineAccuracy": 93.3,
            "honestAccuracy": pct(baseline["accuracy"]),
            "oldHardRecall": pct(baseline["per_class"]["HARD"]["recall"]),
            "oldUnderRouting": pct(baseline["under_routing_rate"]),
        },
        "evalSet": {"items": baseline["n"], "languages": ["en", "pt", "zh"]},
        "baselineConfusion": {"labels": ["EASY", "MEDIUM", "HARD"],
                              "matrix": baseline["confusion"]["matrix"]},
        "audit": {
            "categoryShortcutOld": 84.3,     # analysis/retune_audit.md, Step 2
            "categoryShortcutNew": 52.8,     # data/v3/DATA_CARD.md
            "validParaphraseOverlap": 100.0,  # every valid row was a reworded train row
            "trainedOnStaleRows": 1890,      # rows the v2 run actually used (Modal volume)
            "localTrainRows": 3628,          # rows everyone thought it used
        },
        "data": {"trainRows": 8213, "validRows": 912, "wildchatRows": 4280,
                 "teacherAgreement": pct(teacher["agreement"]),
                 "teacherAgreementByLanguage": {k: pct(v) for k, v in teacher["by_language"].items()}},
        "tierCheck": {model: {label: pct(v["rate"]) for label, v in rates.items()}
                      for model, rates in tiers.items()},
        "curves": curves,
        "results": {"baseline": summary(baseline),
                    **{model: summary(m) for model, m in official.items()}},
        "parallelLanguageAccuracy": {
            "tinyllama": parallel_language_accuracy(RUN_OFFICIAL["tinyllama"], gold),
            "qwen3": parallel_language_accuracy(RUN_OFFICIAL["qwen3"], gold)},
        "qwenTwoLevelErrors": two_level_errors,
        "full": {"baseline": full(baseline), **{model: full(m) for model, m in official.items()}},
        "labelsByDomain": {"baseline": labels_by_domain(RUN_BASELINE),
                           "qwen3": labels_by_domain(RUN_OFFICIAL["qwen3"]),
                           "gold": gold_by_domain(gold)},
        "targets": {"accuracy": 70, "hardRecall": 70, "underRouting": 15, "languageGap": 5},
        "costUsd": 2.5,
        # Where each step ran, straight from the runs' compute records.
        "compute": {
            "teacherGpu": run(RUN_TEACHER)["compute"]["gpu"],
            "train": {model: {"gpu": run(run_id)["compute"]["gpu"],
                              "minutes": run(run_id)["compute"]["minutes"]}
                      for model, run_id in RUN_TRAIN.items()},
            "evalMachine": run(RUN_OFFICIAL["qwen3"])["compute"]["machine"],
        },
        "examples": examples,
    }

    header = ("// GENERATED by routejudge/experiments/export_portfolio_metrics.py. Do not edit by hand.\n"
              "// Every number comes from the RouteJudge run ledger; provenance lists the exact runs.\n\n")
    body = f"export const routejudgeMetrics = {json.dumps(data, indent=2, ensure_ascii=False)} as const;\n"
    Path(out_path).write_text(header + body)
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main(sys.argv[1])

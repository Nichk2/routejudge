"""
Phase 5c: turn the teacher-labeled pool into the final training data.

Pipeline position:
    pool_labeled.jsonl (Phase 5b)  ->  build_train.py  ->  train.jsonl, valid.jsonl, stats.json

Steps, each with the audit finding it answers:
  1. Clean   - drop rows the teacher couldn't label, and rows where the teacher
               and the dataset's own tier disagree by two levels (EASY vs HARD):
               one of them is clearly wrong and we can't tell which.
  2. Leakage - drop "template siblings" of eval items (same first 7 words),
               on top of the near-duplicate removal done in build_pool.py.
  3. Balance - cap each language x label cell, filling it round-robin across
               domains. The old data let category predict the label 85% of
               the time; spreading domains inside each label breaks that link.
  4. Check   - recompute the shortcut baselines (domain, language, length)
               on the result. They must be far weaker than before.
  5. Split   - 90/10 train/validation, stratified by language x label. Every
               row is a distinct source item (no paraphrase families), so a
               row-level split is also a grouped split. Validation is for
               checkpoint selection; eval-v1 stays untouched until the end.

Run from the repo root:  python3 data/v3/build_train.py
"""

import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
V3 = ROOT / "data" / "v3"
SEED = 42
LABELS = ["EASY", "MEDIUM", "HARD"]
TIER = {label: i for i, label in enumerate(LABELS)}
VALID_SHARE = 0.10

# Per-language cap on EASY and MEDIUM, as a multiple of that language's HARD
# count. HARD is the scarcest label (Portuguese users rarely asked hard
# questions), so full balance would throw away most Portuguese data; full
# imbalance would teach "Portuguese -> MEDIUM". 1.6x keeps HARD at ~25% of
# each language while keeping most of the data.
RATIO_TO_HARD = 1.6

# No single domain may fill more than half of a language x label cell. Without
# it, "facts" made up most EASY rows and domain alone predicted the label 55%
# of the time. Tested caps: 0.5 -> 52.8% (drops ~490 easy fact rows, labels
# stay balanced); 0.3 -> 49.3% but drops ~1,200 EASY rows and makes EASY the
# smallest label, which would bias the model toward over-routing. The rest of
# the correlation is real: fact questions are mostly easy in real traffic.
MAX_DOMAIN_SHARE = 0.5


def norm(text):
    return " ".join(re.sub(r"[^\w\s]", " ", text.lower()).split())


def head(text, n=7):
    return " ".join(norm(text).split()[:n])


def majority_baseline(rows, key):
    """Accuracy of always predicting the most common label per group (lower = less shortcut)."""
    groups = defaultdict(Counter)
    for r in rows:
        groups[key(r)][r["label"]] += 1
    return round(sum(c.most_common(1)[0][1] for c in groups.values()) / len(rows), 4)


def length_bucket(r):
    n = len(r["query"])
    return "short" if n < 40 else "medium" if n < 150 else "long" if n < 500 else "very_long"


def main():
    rng = random.Random(SEED)
    pool = [json.loads(line) for line in open(V3 / "pool_labeled.jsonl")]
    eval_heads = {head(json.loads(line)["query"]) for line in open(ROOT / "eval" / "gold_v1.jsonl")
                  if len(norm(json.loads(line)["query"]).split()) >= 7}
    dropped = Counter()

    # ---- 1-2. Clean and remove template siblings ----
    rows = []
    for r in pool:
        t = r["teacher"]
        if t is None:
            dropped["unlabeled"] += 1
            continue
        if r["prior"] and abs(TIER[r["prior"]] - TIER[t["label"]]) == 2:
            dropped["prior_conflict_2_tiers"] += 1
            continue
        if head(r["query"]) in eval_heads:
            dropped["eval_template_sibling"] += 1
            continue
        rows.append({
            "query": r["query"], "label": t["label"],
            # Teacher's domain, falling back to the dataset hint; reporting only,
            # never shown to the classifier.
            "domain": t["domain"] or r["domain_hint"] or "facts",
            "language": r["language"], "source": r["source"], "source_id": r["source_id"],
            "license": r["license"], "teacher_reason": t["reason"],
        })

    # ---- 3. Balance: cap per language x label, round-robin over domains ----
    cells = defaultdict(lambda: defaultdict(list))  # (lang, label) -> domain -> rows
    for r in rows:
        cells[(r["language"], r["label"])][r["domain"]].append(r)
    hard_count = {lang: sum(len(v) for v in cells[(lang, "HARD")].values()) for lang in ("en", "pt", "zh")}

    kept = []
    for (lang, label), by_domain in sorted(cells.items()):
        available = sum(len(v) for v in by_domain.values())
        cap = available if label == "HARD" else min(available, int(RATIO_TO_HARD * hard_count[lang]))
        buckets = {d: rng.sample(v, len(v)) for d, v in sorted(by_domain.items())}
        domain_limit = max(1, int(MAX_DOMAIN_SHARE * cap))
        per_domain = Counter()
        picked = []
        # Round-robin: one row from each domain in turn, so the label isn't
        # dominated by whichever domain happens to be largest. A domain that
        # reaches its share limit stops contributing; if the other domains run
        # out first, the cell simply ends up smaller than the cap.
        while len(picked) < cap and buckets:
            for d in list(buckets):
                if buckets[d] and len(picked) < cap and per_domain[d] < domain_limit:
                    picked.append(buckets[d].pop())
                    per_domain[d] += 1
                if not buckets[d] or per_domain[d] >= domain_limit:
                    del buckets[d]
        kept += picked
        dropped[f"balance_cap_{lang}_{label}"] += available - len(picked)

    # ---- 4. Shortcut checks ----
    checks = {
        "domain_majority_accuracy": majority_baseline(kept, lambda r: r["domain"]),
        "language_majority_accuracy": majority_baseline(kept, lambda r: r["language"]),
        "length_bucket_majority_accuracy": majority_baseline(kept, length_bucket),
        "source_majority_accuracy": majority_baseline(kept, lambda r: r["source"]),
        "global_majority_accuracy": majority_baseline(kept, lambda r: "all"),
        "old_data_category_majority_accuracy": 0.843,  # audit, train.jsonl v2
    }

    # ---- 5. Stratified split ----
    by_stratum = defaultdict(list)
    for r in kept:
        by_stratum[(r["language"], r["label"])].append(r)
    train, valid = [], []
    for key in sorted(by_stratum):
        group = by_stratum[key]
        rng.shuffle(group)
        n_valid = round(len(group) * VALID_SHARE)
        valid += group[:n_valid]
        train += group[n_valid:]
    rng.shuffle(train)
    rng.shuffle(valid)

    for name, data in (("train", train), ("valid", valid)):
        with open(V3 / f"{name}.jsonl", "w") as f:
            for r in data:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")

    def table(data):
        return {lang: {label: sum(1 for r in data if r["language"] == lang and r["label"] == label)
                       for label in LABELS} for lang in ("en", "pt", "zh")}

    stats = {
        "pool_rows": len(pool), "after_cleaning": len(rows), "after_balancing": len(kept),
        "train_rows": len(train), "valid_rows": len(valid), "dropped": dict(dropped),
        "train_language_x_label": table(train), "valid_language_x_label": table(valid),
        "train_labels": dict(Counter(r["label"] for r in train)),
        "train_domain_x_label": {d: {label: sum(1 for r in train if r["domain"] == d and r["label"] == label)
                                     for label in LABELS} for d in sorted({r["domain"] for r in train})},
        "train_sources": dict(Counter(r["source"] for r in train)),
        "shortcut_checks": checks,
    }
    (V3 / "stats.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(stats, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()

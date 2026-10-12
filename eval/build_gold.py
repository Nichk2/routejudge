"""
Assemble the frozen eval set eval/gold_v1.jsonl (final step of Phase 2).

Inputs (all in eval/ unless noted):
    candidates_v1.jsonl   dataset samples from build_candidates.py
    review_v1.py          gold label per candidate (overrides dataset priors)
    handwritten_v1.py     items for cells the datasets leave empty
    ../leaderboard.db     real RouteJudge queries (read-only), labels below

Why a cap per cell: public datasets are lopsided (dozens of English EASY
facts, very few HARD creative). Without a cap, overall accuracy would mostly
measure the biggest cell, which is how the old 93% hid the topic shortcut.
Each language x domain x label cell keeps at most CAP items, so every cell
carries similar weight in the averages.

Once written and committed, gold_v1.jsonl is frozen: later fixes go into a
gold_v2 with its own hash, so earlier run results stay comparable.
"""

import json
import random
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
from handwritten_v1 import ITEMS, TORN  # noqa: E402
from review_v1 import REVIEW  # noqa: E402

OUT = HERE / "gold_v1.jsonl"
CAP = 8   # max items per language x domain x label cell
SEED = 42  # fixed so the capped sample is reproducible
LABELS = ["EASY", "MEDIUM", "HARD"]

# Real queries from leaderboard.db.query_history, labeled in the pre-retune
# audit (analysis/retune_audit.md, Step 7). id -> (label, domain, language).
# id 4 is skipped: exact duplicate of id 3.
QUERY_HISTORY_GOLD = {
    1: ("MEDIUM", "coding", "en"), 2: ("EASY", "facts", "en"), 3: ("MEDIUM", "coding", "en"),
    8: ("EASY", "math", "pt"), 9: ("EASY", "facts", "pt"), 10: ("MEDIUM", "creative", "pt"),
    11: ("EASY", "math", "pt"), 12: ("EASY", "facts", "pt"), 13: ("EASY", "facts", "pt"),
    14: ("MEDIUM", "advice", "pt"), 15: ("MEDIUM", "facts", "pt"), 16: ("MEDIUM", "facts", "pt"),
    37: ("MEDIUM", "coding", "pt"), 38: ("MEDIUM", "creative", "pt"), 39: ("EASY", "facts", "pt"),
    40: ("MEDIUM", "facts", "pt"), 41: ("HARD", "language", "pt"), 42: ("HARD", "math", "pt"),
    43: ("HARD", "math", "pt"), 44: ("MEDIUM", "coding", "pt"), 45: ("HARD", "creative", "pt"),
    46: ("EASY", "facts", "pt"), 47: ("HARD", "reasoning", "pt"), 48: ("EASY", "math", "pt"),
    49: ("MEDIUM", "reasoning", "pt"), 50: ("EASY", "math", "pt"), 51: ("HARD", "reasoning", "pt"),
    52: ("HARD", "reasoning", "pt"), 53: ("HARD", "math", "pt"), 54: ("HARD", "math", "pt"),
    55: ("HARD", "math", "pt"),
}


def norm(q):
    """Normalization for duplicate detection (case, punctuation, spacing)."""
    return " ".join(re.sub(r"[^\w\s]", " ", q.lower()).split())


def row(query, label, language, domain, source, label_source, ambiguous=False,
        notes="", reference_answer=None, license_=None, extra=None):
    # Field names follow docs/labeling_rubric.md section 7.
    return {
        "query": query, "label": label, "language": language, "domain": domain,
        "source": source, "label_source": label_source, "ambiguous": ambiguous,
        "notes": notes, "reference_answer": reference_answer, "license": license_,
        **(extra or {}),
    }


def from_candidates():
    out = []
    for line in open(HERE / "candidates_v1.jsonl"):
        c = json.loads(line)
        decision = REVIEW[c["cand_id"]]
        # REVIEW values are a label, (label, note) or (label, note, domain).
        label, note, domain = (decision, "", c["domain"]) if isinstance(decision, str) else (
            decision[0], decision[1], decision[2] if len(decision) > 2 else c["domain"])
        # Keep the prior next to the gold label: the dashboard can show how
        # often dataset tiers disagree with the rubric.
        out.append(row(c["query"], label, c["language"], domain, c["source"],
                       "rubric-claude", ambiguous="torn" in note, notes=note,
                       reference_answer=c["reference_answer"], license_=c["license"],
                       extra={"prior_label": c["prior_label"], "cand_id": c["cand_id"]}))
    return out


def from_query_history():
    # Read-only connection: the eval build must never touch the app's database.
    con = sqlite3.connect(f"file:{ROOT / 'leaderboard.db'}?mode=ro", uri=True)
    rows = dict(con.execute("SELECT id, query FROM query_history").fetchall())
    con.close()
    return [row(rows[i], label, lang, domain, "query_history", "rubric-claude",
                extra={"history_id": i})
            for i, (label, domain, lang) in QUERY_HISTORY_GOLD.items()]


def from_handwritten():
    return [row(q, label, lang, domain, "hand-written", "rubric-claude",
                ambiguous=q in TORN, notes="torn" if q in TORN else "", reference_answer=ans)
            for lang, domain, label, q, ans in ITEMS]


def build():
    rng = random.Random(SEED)
    # Order matters for de-duplication: real queries first, then hand-written,
    # then dataset items, so the more realistic version of a query is kept.
    pool, seen, dropped_dupes = [], set(), 0
    for r in from_query_history() + from_handwritten() + from_candidates():
        key = norm(r["query"])
        if key in seen:
            dropped_dupes += 1
            continue
        seen.add(key)
        pool.append(r)

    # Cap each cell. Real and hand-written items are always kept (they exist
    # to fill gaps); only dataset items are subsampled.
    cells = defaultdict(list)
    for r in pool:
        cells[(r["language"], r["domain"], r["label"])].append(r)
    kept = []
    for key in sorted(cells):
        fixed = [r for r in cells[key] if r["source"] in ("query_history", "hand-written")]
        sampled = [r for r in cells[key] if r not in fixed]
        rng.shuffle(sampled)
        kept += fixed + sampled[:max(0, CAP - len(fixed))]

    kept.sort(key=lambda r: (r["language"], r["domain"], LABELS.index(r["label"])))
    for i, r in enumerate(kept, 1):
        r["eval_id"] = f"e{i:04d}"
    return kept, dropped_dupes


def report(rows):
    """Print the composition table so gaps are visible before freezing."""
    counts = Counter((r["language"], r["domain"], r["label"]) for r in rows)
    print(f"{len(rows)} items  |  labels: {dict(Counter(r['label'] for r in rows))}"
          f"  |  languages: {dict(Counter(r['language'] for r in rows))}")
    for lang in ("en", "pt", "zh"):
        print(f"\n{lang:4}{'domain':11}" + "".join(f"{l:>8}" for l in LABELS))
        for domain in sorted({d for (l, d, _) in counts if l == lang}):
            print(f"    {domain:11}" + "".join(f"{counts[(lang, domain, l)]:>8}" for l in LABELS))
    print("\nsources:", dict(Counter(r["source"].split("/")[0] for r in rows)))
    print("ambiguous (torn) items:", sum(r["ambiguous"] for r in rows))


if __name__ == "__main__":
    rows, dupes = build()
    with open(OUT, "w") as f:
        for r in rows:
            f.write(json.dumps({"eval_id": r.pop("eval_id"), **r}, ensure_ascii=False) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}  (dropped {dupes} duplicate queries)\n")
    report([json.loads(line) for line in open(OUT)])

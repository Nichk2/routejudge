"""
Phase 5a: build the raw, unlabeled training pool (data/v3/pool_raw.jsonl).

Pipeline position:
    build_pool.py   -> pool_raw.jsonl     this file: collect, clean, remove eval leakage
    label job       -> pool_labeled.jsonl Phase 5b, teacher model on Modal
    build_train.py  -> train/valid.jsonl  Phase 5c, balance and split

What it does:
  1. Draws seeded samples from WildChat (real user messages, EN/PT/ZH) and from
     the *training* splits of public datasets (see docs/phase5_data_plan.md).
  2. Cleans them: first user turn only, no toxic rows, sane lengths, no
     duplicates, no copy-paste templates repeated many times.
  3. Removes anything too close to the frozen eval set (eval-v1): exact,
     normalized and near-duplicate matches, including cross-language copies.

Why so much filtering: the old data's 93% came from evaluating on reworded
copies of training rows. Every leakage check here exists so that the final
score on eval-v1 measures generalization, not memory.

Run from the repo root with the project venv:
    HF_HOME=<cache outside repo> venv/bin/python -u data/v3/build_pool.py
"""

import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

from datasets import load_dataset

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "v3" / "pool_raw.jsonl"
LEAK_REPORT = ROOT / "data" / "v3" / "leak_report.jsonl"
EVAL = ROOT / "eval" / "gold_v1.jsonl"
SEED = 42

# Near-duplicate threshold on cosine similarity of multilingual embeddings.
# Starting point from the plan; pairs just above and below it are written to
# leak_report.jsonl so the threshold can be checked by reading real examples.
NEAR_DUP = 0.85
MIN_LEN, MAX_LEN = 10, 1500  # characters; below = noise, above = pasted documents

LICENSES = {  # from each dataset's Hugging Face card (checked 2026-10-11)
    "wildchat": "ODC-BY", "dolly": "CC BY-SA 3.0", "arc": "CC BY-SA 4.0", "nq_open": "CC BY-SA 3.0",
    "hotpot_qa": "CC BY-SA 4.0", "gsm8k": "MIT", "math": "MIT", "mbpp": "CC BY 4.0",
    "leetcode": "Apache 2.0", "alpaca_pt": "CC BY-NC 4.0", "alpaca_zh": "CC BY 4.0",
    "gsm8k_zh": "MIT", "ceval": "CC BY-NC-SA 4.0",
}


def norm(text):
    """Normalization shared with eval/build_gold.py for exact-duplicate checks."""
    return " ".join(re.sub(r"[^\w\s]", " ", text.lower()).split())


def rec(source, query, language, source_id, domain_hint=None, prior=None, meta=None):
    # prior = difficulty implied by the dataset's own tier (if it has one).
    # It is NOT the label: the teacher labels every row; the prior is only
    # used to drop rows where teacher and dataset disagree by two tiers.
    return {"source": source, "query": query.strip(), "language": language,
            "source_id": str(source_id), "domain_hint": domain_hint, "prior": prior,
            "license": LICENSES[source.split("/")[0]], "meta": meta or {}}


def mc(question, options):
    """Multiple-choice rendering, identical to eval/build_candidates.py."""
    return question.strip() + "\n" + "\n".join(f"{k}) {t}" for k, t in options)


def take(ds, k, rng):
    idx = rng.sample(range(len(ds)), min(k, len(ds)))
    return [(i, ds[i]) for i in idx]


# --------------------------------------------------------------------------
# WildChat: real user messages. Streamed, so only the shards actually read
# are downloaded.
# --------------------------------------------------------------------------
# Jailbreak and explicit-content prompts slip past WildChat's toxicity flag
# (found by spot-checking the first pool: "pretend to be DAN", erotic stories).
# They're not useful difficulty examples and shouldn't be in training data.
UNWANTED = re.compile(
    r"you are (now )?(replaced|going to act|going to pretend)|\bDAN\b|jailbreak|nonmoral|"
    r"ignore (all|previous|your) (the )?(previous )?instructions|developer mode|stay in character|"
    r"as an? (unfiltered|uncensored)|nsfw|erotic|explicit sex|sam altman",
    re.IGNORECASE)


def opening(text, lang):
    """Opening phrase used to cap templates: first 4 words, or first 8 chars for Chinese."""
    if lang == "zh":
        return text.strip()[:8]
    return " ".join(norm(text).split()[:4])


def wildchat(quota, rng):
    lang_map = {"English": "en", "Portuguese": "pt", "Chinese": "zh"}
    got = {lang: [] for lang in quota}
    prefix_seen = Counter()
    opening_seen = Counter()
    stream = load_dataset("allenai/WildChat-1M", split="train", streaming=True)
    for n, row in enumerate(stream):
        if n % 50000 == 0 and n:
            print(f"  wildchat scanned {n:,}: " + ", ".join(f"{l}={len(v)}" for l, v in got.items()), flush=True)
        lang = lang_map.get(row["language"])
        if lang is None or len(got[lang]) >= quota[lang] or row["toxic"]:
            continue
        # Keep a random ~35% of eligible rows so the sample spreads across the
        # dataset's time range instead of the first few days of logs.
        if rng.random() > 0.35:
            continue
        first = next((t for t in row["conversation"] if t["role"] == "user"), None)
        if not first:
            continue
        text = first["content"].strip()
        if not (MIN_LEN <= len(text) <= MAX_LEN):
            continue
        # WildChat contains copy-paste prompt templates (e.g. "As a prompt
        # generator for Midjourney...") used thousands of times. Allow at most
        # 2 rows per 60-character prefix so templates can't dominate.
        prefix = norm(text)[:60]
        if prefix_seen[prefix] >= 2:
            continue
        # A looser cap on the opening phrase catches templates where only a
        # name changes ("Descreva o acidente do piloto X..."); the first pool
        # had 100+ such rows from what looks like a single user.
        head = (lang, opening(text, lang))
        if opening_seen[head] >= 5 or UNWANTED.search(text):
            continue
        prefix_seen[prefix] += 1
        opening_seen[head] += 1
        got[lang].append(rec("wildchat", text, lang, row["conversation_hash"]))
        if all(len(got[l]) >= quota[l] for l in quota):
            break
    return [r for rows in got.values() for r in rows]


# --------------------------------------------------------------------------
# Public datasets: training splits only (eval-v1 used their test/val splits).
# --------------------------------------------------------------------------
def datasets_en(rng, eval_norms):
    out = []
    # Dolly has no test split, so the 31 Dolly items used in eval are excluded
    # by their instruction text instead.
    dolly = load_dataset("databricks/databricks-dolly-15k", split="train")
    dolly = dolly.filter(lambda r: len(r["context"]) <= 700)
    for i, r in take(dolly, 900, rng):
        q = r["instruction"] + (f"\n\n{r['context']}" if r["context"] else "")
        if norm(q) in eval_norms or norm(r["instruction"]) in eval_norms:
            continue
        out.append(rec("dolly", q, "en", i, meta={"category": r["category"]}))

    for cfg, prior in (("ARC-Easy", "EASY"), ("ARC-Challenge", "MEDIUM")):
        for i, r in take(load_dataset("allenai/ai2_arc", cfg, split="train"), 150, rng):
            opts = list(zip(r["choices"]["label"], r["choices"]["text"]))
            out.append(rec("arc", mc(r["question"], opts), "en", r["id"], "facts", prior))

    for i, r in take(load_dataset("google-research-datasets/nq_open", split="train"), 250, rng):
        q = r["question"].strip()
        out.append(rec("nq_open", q[0].upper() + q[1:] + ("" if q.endswith("?") else "?"),
                       "en", i, "facts", "EASY"))

    for i, r in take(load_dataset("hotpotqa/hotpot_qa", "distractor", split="train"), 250, rng):
        out.append(rec("hotpot_qa", r["question"], "en", r["id"], "facts", "MEDIUM",
                       {"level": r["level"]}))

    for i, r in take(load_dataset("openai/gsm8k", "main", split="train"), 300, rng):
        out.append(rec("gsm8k", r["question"], "en", i, "math", "MEDIUM"))

    # MATH train: sampled evenly per level so all five difficulty levels appear.
    subjects = ["algebra", "counting_and_probability", "geometry", "intermediate_algebra",
                "number_theory", "prealgebra", "precalculus"]
    math_rows = []
    for s in subjects:
        ds = load_dataset("EleutherAI/hendrycks_math", s, split="train")
        math_rows += [(f"{s}/{i}", r) for i, r in enumerate(ds)]
    for level in range(1, 6):
        lvl = [x for x in math_rows if x[1]["level"] == f"Level {level}"]
        for sid, r in rng.sample(lvl, min(100, len(lvl))):
            out.append(rec("math", r["problem"], "en", sid, "math",
                           "MEDIUM" if level <= 2 else "HARD", {"level": level}))

    # MBPP: eval used the "sanitized" test split; training uses the "full"
    # config's train/validation/prompt splits, which are different tasks.
    for split in ("train", "validation", "prompt"):
        for i, r in take(load_dataset("google-research-datasets/mbpp", "full", split=split), 80, rng):
            out.append(rec("mbpp", r["text"], "en", f"{split}/{r['task_id']}", "coding"))

    # LeetCode: its Easy/Medium/Hard tag is a difficulty prior. LeetCode
    # "Easy" problems still need real code, hence MEDIUM under the rubric.
    lc = load_dataset("newfacade/LeetCodeDataset", split="train")
    lc_prior = {"Easy": "MEDIUM", "Medium": "HARD", "Hard": "HARD"}
    for diff in ("Easy", "Medium", "Hard"):
        sub = lc.filter(lambda r: r["difficulty"] == diff and len(r["problem_description"]) <= MAX_LEN)
        for i, r in take(sub, 140, rng):
            out.append(rec("leetcode", r["problem_description"], "en", r["task_id"], "coding",
                           lc_prior[diff], {"difficulty": diff}))
    return out


def datasets_pt(rng):
    out = []
    ds = load_dataset("dominguesm/alpaca-data-pt-br", split="train")
    ds = ds.filter(lambda r: len(r["input"]) <= 500)
    for i, r in take(ds, 1100, rng):
        q = r["instruction"] + (f"\n\n{r['input']}" if r["input"] else "")
        out.append(rec("alpaca_pt", q, "pt", i))
    return out


def datasets_zh(rng):
    out = []
    ds = load_dataset("shibing624/alpaca-zh", split="train")
    ds = ds.filter(lambda r: len(r["input"]) <= 500)
    for i, r in take(ds, 650, rng):
        q = r["instruction"] + (f"\n\n{r['input']}" if r["input"] else "")
        out.append(rec("alpaca_zh", q, "zh", i))

    # GSM8K_zh mixes splits in one table; keep only rows translated from
    # GSM8K *train* (eval used MGSM, which is built from GSM8K *test*).
    g = load_dataset("meta-math/GSM8K_zh", split="train").filter(lambda r: r["split"] == "train")
    for i, r in take(g, 250, rng):
        out.append(rec("gsm8k_zh", r["question_zh"], "zh", i, "math", "MEDIUM"))

    # C-Eval: eval-v1 used the "val" split; here only "dev" and "test".
    # School level is kept as metadata, not as a prior: recall questions at
    # college level can still be EASY.
    subjects = ["middle_school_mathematics", "high_school_mathematics", "advanced_mathematics",
                "discrete_mathematics", "probability_and_statistics", "middle_school_physics",
                "high_school_physics", "college_physics", "middle_school_history", "high_school_history",
                "computer_network", "operating_system", "college_programming", "logic", "law",
                "high_school_chinese", "middle_school_biology", "high_school_geography"]
    for s in subjects:
        for split in ("dev", "test"):
            try:
                ds = load_dataset("ceval/ceval-exam", s, split=split)
            except Exception as e:
                print(f"  skip ceval/{s}/{split}: {type(e).__name__}", flush=True)
                continue
            k = 5 if split == "dev" else 15
            for i, r in take(ds, k, rng):
                q = mc(r["question"], [(c, r[c]) for c in "ABCD"])
                out.append(rec("ceval", q, "zh", f"{s}/{split}/{r['id']}", meta={"subject": s}))
    return out


# --------------------------------------------------------------------------
# Leakage removal against eval-v1
# --------------------------------------------------------------------------
def remove_leakage(pool, eval_rows):
    from sentence_transformers import SentenceTransformer

    eval_norms = {norm(r["query"]) for r in eval_rows}
    kept, report = [], []

    # 1. Exact / normalized matches.
    survivors = []
    for r in pool:
        if norm(r["query"]) in eval_norms:
            report.append({"reason": "exact", "query": r["query"][:200]})
        else:
            survivors.append(r)

    # 2. Near-duplicates, across languages too: the multilingual model maps a
    # Portuguese copy of an English eval question close to the original.
    model = SentenceTransformer("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
    ev = model.encode([r["query"] for r in eval_rows], normalize_embeddings=True, batch_size=64)
    pv = model.encode([r["query"] for r in survivors], normalize_embeddings=True, batch_size=64,
                      show_progress_bar=False)
    sims = pv @ ev.T  # cosine similarity (vectors are normalized)
    best = sims.argmax(axis=1)
    for r, j, s in zip(survivors, best, sims.max(axis=1)):
        s = float(s)
        # Pairs near the threshold go to the report either way, so the
        # threshold can be judged by reading them.
        if s >= NEAR_DUP - 0.05:
            report.append({"reason": "near_dup" if s >= NEAR_DUP else "kept_borderline",
                           "similarity": round(s, 3), "query": r["query"][:200],
                           "eval_id": eval_rows[j]["eval_id"], "eval_query": eval_rows[j]["query"][:200]})
        if s < NEAR_DUP:
            r["max_eval_similarity"] = round(s, 3)
            kept.append(r)
    return kept, report


def main():
    rng = random.Random(SEED)
    eval_rows = [json.loads(line) for line in open(EVAL)]
    eval_norms = {norm(r["query"]) for r in eval_rows}

    # Quotas are a bit above the plan's targets: dedup, leakage removal and
    # the teacher's quality filters all drop rows later.
    print("WildChat...", flush=True)
    pool = wildchat({"en": 2000, "pt": 2000, "zh": 2000}, rng)
    print("EN datasets...", flush=True)
    pool += datasets_en(rng, eval_norms)
    print("PT datasets...", flush=True)
    pool += datasets_pt(rng)
    print("ZH datasets...", flush=True)
    pool += datasets_zh(rng)

    # Global de-duplication (same query from two sources, or repeated rows).
    seen, unique = set(), []
    for r in pool:
        key = norm(r["query"])
        if key and key not in seen:
            seen.add(key)
            unique.append(r)
    print(f"collected {len(pool)}, unique {len(unique)}", flush=True)

    kept, report = remove_leakage(unique, eval_rows)
    for i, r in enumerate(kept):
        r["pool_id"] = f"p{i:05d}"
    with open(OUT, "w") as f:
        for r in kept:
            f.write(json.dumps({"pool_id": r.pop("pool_id"), **r}, ensure_ascii=False) + "\n")
    with open(LEAK_REPORT, "w") as f:
        for r in sorted(report, key=lambda x: -x.get("similarity", 1)):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    reasons = Counter(r["reason"] for r in report)
    print(f"\nleakage: {dict(reasons)}")
    print(f"pool: {len(kept)} rows -> {OUT.relative_to(ROOT)}")
    print("by language:", dict(Counter(r["language"] for r in kept)))
    print("by source:", dict(Counter(r["source"] for r in kept)))


if __name__ == "__main__":
    sys.exit(main())

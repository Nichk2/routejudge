"""
Build the candidate pool for the frozen eval set (Phase 2 of the retune).

Pipeline position:
    build_candidates.py  ->  eval/candidates_v1.jsonl   (this file: raw pool, prior labels)
    human/LLM review     ->  eval/gold_v1.jsonl         (final labels per docs/labeling_rubric.md)

What it does: draws small, seeded samples from public datasets that carry
their own difficulty signal or reference answers, and normalizes them into
one record format. Labels here are only *priors* taken from the dataset's
tier (rubric section 6); every item is read and labeled in the review step.

Why public datasets: the audit showed the old eval set was paraphrases of the
training data. Items from independent sources, which will be excluded from
training later, give an honest held-out test. Reference answers are kept so
Phase 4 can check whether local models actually answer correctly, without
paying for a judge model.

Run from the repo root with the project venv:
    HF_HOME=<cache dir outside the repo> venv/bin/python eval/build_candidates.py
"""

import json
import random
from pathlib import Path

from datasets import load_dataset

OUT = Path(__file__).resolve().parent / "candidates_v1.jsonl"
SEED = 42  # fixed so the pool can be rebuilt identically


def sample(ds, k, rng):
    """Seeded sample of k rows without replacement (all rows if fewer)."""
    idx = rng.sample(range(len(ds)), min(k, len(ds)))
    return [ds[i] for i in idx]


def mc(question, options):
    """Render a multiple-choice question as one query string, as a user would paste it."""
    return question.strip() + "\n" + "\n".join(f"{key}) {text}" for key, text in options)


def record(source, query, language, domain, prior, answer, license_, meta=None):
    # One normalized shape for every source. "prior_label" is deliberately not
    # called "label": it's a starting guess from the dataset tier, not gold.
    return {
        "source": source,
        "query": query.strip(),
        "language": language,
        "domain": domain,
        "prior_label": prior,
        "reference_answer": answer,
        "license": license_,
        "meta": meta or {},
    }


def build():
    # One RNG for the whole run: same seed + same order of sources = same pool.
    rng = random.Random(SEED)
    out = []

    # --- Facts / science (EN) -------------------------------------------------
    # ARC's Easy vs Challenge split is a built-in difficulty signal.
    for cfg, prior, k in [("ARC-Easy", "EASY", 12), ("ARC-Challenge", "MEDIUM", 12)]:
        for r in sample(load_dataset("allenai/ai2_arc", cfg, split="test"), k, rng):
            opts = list(zip(r["choices"]["label"], r["choices"]["text"]))
            out.append(record(f"arc/{cfg}", mc(r["question"], opts), "en", "facts", prior,
                              r["answerKey"], "CC BY-SA 4.0"))

    # Natural Questions: real search-engine questions, single-hop -> EASY prior.
    for r in sample(load_dataset("google-research-datasets/nq_open", split="validation"), 15, rng):
        q = r["question"].strip()
        q = q[0].upper() + q[1:] + ("" if q.endswith("?") else "?")
        out.append(record("nq_open", q, "en", "facts", "EASY", r["answer"], "CC BY-SA 3.0"))

    # HotpotQA: multi-hop questions (two documents must be combined).
    for r in sample(load_dataset("hotpotqa/hotpot_qa", "distractor", split="validation"), 12, rng):
        out.append(record("hotpot_qa", r["question"], "en", "facts", "MEDIUM", r["answer"],
                          "CC BY-SA 4.0", {"type": r["type"], "level": r["level"]}))

    # --- Math (EN) -------------------------------------------------------------
    # GSM8K: grade-school word problems needing several arithmetic steps.
    for r in sample(load_dataset("openai/gsm8k", "main", split="test"), 12, rng):
        out.append(record("gsm8k", r["question"], "en", "math", "MEDIUM",
                          r["answer"].split("####")[-1].strip(), "MIT"))

    # MATH-500: competition math with levels 1-5. Sampled per level so the
    # pool covers the whole range instead of whatever the random draw favors.
    math500 = load_dataset("HuggingFaceH4/MATH-500", split="test")
    for levels, prior, k in [((1, 2), "MEDIUM", 6), ((3,), "HARD", 4), ((4, 5), "HARD", 10)]:
        subset = math500.filter(lambda r: r["level"] in levels)
        for r in sample(subset, k, rng):
            out.append(record("math500", r["problem"], "en", "math", prior, r["answer"], "MIT",
                              {"level": r["level"], "subject": r["subject"]}))

    # --- Coding (EN) -------------------------------------------------------------
    # MBPP: short, basic Python tasks. (APPS, for hard coding, only ships as a
    # loading script that current `datasets` refuses to run; hard coding items
    # are hand-written in the review step instead.)
    for r in sample(load_dataset("google-research-datasets/mbpp", "sanitized", split="test"), 12, rng):
        out.append(record("mbpp", r["prompt"], "en", "coding", "MEDIUM", r["code"], "CC BY 4.0"))

    # --- General instructions (EN) ------------------------------------------------
    # Dolly-15k: human-written requests. Its category is a task type, not a
    # difficulty, so there is no prior: each item is labeled in review.
    dolly = load_dataset("databricks/databricks-dolly-15k", split="train")
    dolly_plan = {  # category -> (domain used for reporting, how many)
        "creative_writing": ("creative", 12),
        "brainstorming": ("creative", 6),
        "open_qa": ("facts", 8),
        "general_qa": ("advice", 10),
        "classification": ("language", 5),
        "summarization": ("language", 6),
    }
    for cat, (domain, k) in dolly_plan.items():
        # Keep context-based items short: a pasted wall of text would make
        # query length, not reasoning, the most visible feature.
        subset = dolly.filter(lambda r: r["category"] == cat and len(r["context"]) <= 700)
        for r in sample(subset, k, rng):
            q = r["instruction"] + (f"\n\n{r['context']}" if r["context"] else "")
            out.append(record(f"dolly/{cat}", q, "en", domain, None, r["response"], "CC BY-SA 3.0"))

    # --- Chinese -------------------------------------------------------------
    # MGSM zh: GSM8K-style word problems written in Chinese.
    for r in sample(load_dataset("juletxara/mgsm", "zh", split="test"), 12, rng):
        out.append(record("mgsm/zh", r["question"], "zh", "math", "MEDIUM", r["answer_number"], "CC BY-SA 4.0"))

    # C-Eval: Chinese exam questions grouped by school level. The level is a
    # hint, not a label: a college-level *recall* question can still be EASY.
    ceval_plan = [  # (subject, domain, k)
        ("middle_school_mathematics", "math", 4),
        ("high_school_mathematics", "math", 4),
        ("advanced_mathematics", "math", 4),
        ("middle_school_history", "facts", 4),
        ("high_school_physics", "facts", 4),
        ("college_programming", "coding", 4),
        ("logic", "reasoning", 5),
    ]
    for subject, domain, k in ceval_plan:
        try:
            ds = load_dataset("ceval/ceval-exam", subject, split="val")
        except Exception as e:  # a renamed subject shouldn't kill the whole build
            print(f"skip ceval/{subject}: {type(e).__name__}")
            continue
        for r in sample(ds, k, rng):
            q = mc(r["question"], [(c, r[c]) for c in "ABCD"])
            out.append(record(f"ceval/{subject}", q, "zh", domain, None, r["answer"],
                              "CC BY-NC-SA 4.0"))  # non-commercial: fine for a portfolio, noted

    return out


if __name__ == "__main__":
    rows = build()
    # ensure_ascii=False keeps Chinese/Portuguese readable in the file for review.
    with open(OUT, "w") as f:
        for i, r in enumerate(rows):
            f.write(json.dumps({"cand_id": f"c{i:04d}", **r}, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} candidates to {OUT}")

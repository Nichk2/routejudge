"""
Phase 4: real-world tier check.

Question this answers: do the rubric's labels match what the routing tiers can
actually do? The local tier models answer every eval item that has a
checkable reference answer:

    tinyllama   -> the EASY tier
    qwen2.5:3b  -> the MEDIUM tier

If the labels are well calibrated, tinyllama should solve most EASY items,
qwen2.5:3b most EASY and MEDIUM items, and both should struggle on HARD ones.
Items where the evidence clearly contradicts the label are listed for review
(the rubric's "hybrid" rule: evidence informs a review, it never silently
overwrites a gold label).

Why only some items: grading must be free and automatic, so only items with
a short reference answer are used (multiple choice, numbers, short facts).
Open-ended items (essays, code, advice) would need a paid judge model.

Usage (repo root, project venv, Ollama running):
    venv/bin/python -u experiments/tier_check.py
Resumable: answers are appended to the output file one by one, so an
interrupted run continues where it stopped.
"""

import json
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

import ollama

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from experiments.ledger import data_ref, new_run, write_run  # noqa: E402

GOLD = ROOT / "eval" / "gold_v1.jsonl"
OUT = ROOT / "experiments" / "tier_check" / "answers_v1.jsonl"
MODELS = {"tinyllama": "EASY", "qwen2.5:3b": "MEDIUM"}  # model -> tier it serves
LABELS = ["EASY", "MEDIUM", "HARD"]

# Same instruction for both models and every language, so differences in the
# results come from the models, not the prompt. Asking for a fixed last line
# makes the answer extractable without a judge model.
SYSTEM = ("Answer the user's question. Think step by step if needed. "
          "End with one last line in exactly this form: 'Final answer: <answer>'. "
          "For multiple choice, the final answer is only the option letter.")
MAX_TOKENS = 600  # enough for multi-step math; caps time on an 8 GB Mac


def gradable(item):
    """Items with a short reference answer that can be checked automatically."""
    source = item["source"].split("/")[0]
    return item["reference_answer"] not in (None, "") and source not in ("dolly", "mbpp")


def norm(text):
    """Loose normalization: case, LaTeX wrappers, spaces and punctuation."""
    text = str(text).lower()
    text = re.sub(r"\\text\{([^}]*)\}|\\mathrm\{([^}]*)\}", r"\1\2", text)
    text = text.replace("\\left", "").replace("\\right", "").replace("$", "").replace("^\\circ", "")
    return re.sub(r"[\s,.;:!?()'\"“”‘’。，、：；！？（）]", "", text)


def final_answer(output):
    """Text after the last 'Final answer:' (falls back to the last non-empty line)."""
    matches = re.findall(r"final answer\s*[:：]\s*(.+)", output, flags=re.IGNORECASE)
    if matches:
        return matches[-1].strip()
    lines = [line for line in output.strip().splitlines() if line.strip()]
    return lines[-1].strip() if lines else ""


def grade(item, output):
    """
    Returns (correct, needs_review). needs_review marks cases the automatic
    check can't settle (no final line, or free-text reference answers), which
    are then checked by hand before the results are used.
    """
    ref = item["reference_answer"]
    refs = ref if isinstance(ref, list) else [ref]  # Natural Questions lists aliases
    answer = final_answer(output)
    has_final = bool(re.search(r"final answer", output, flags=re.IGNORECASE))
    # Multiple choice (ARC, C-Eval): compare the option letter only.
    if item["source"].split("/")[0] in ("arc", "ceval"):
        letter = re.search(r"\b([A-E])\b", answer.upper())
        return (bool(letter) and letter.group(1) == str(ref).strip().upper(), not has_final)
    # Everything else: the normalized reference must appear in the final answer.
    na = norm(answer)
    correct = any(norm(r) and norm(r) in na for r in refs)
    # Hand-written references are sometimes phrases ("Draw from 'mixed'"), so a
    # miss there is reviewed by hand instead of trusted.
    review = (not has_final) or (not correct and item["source"] == "hand-written")
    return correct, review


def run():
    items = [json.loads(line) for line in open(GOLD)]
    items = [it for it in items if gradable(it)]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if OUT.exists():
        done = {(r["eval_id"], r["model"]) for r in map(json.loads, open(OUT))}

    todo = [(m, it) for m in MODELS for it in items if (it["eval_id"], m) not in done]
    print(f"{len(items)} gradable items, {len(todo)} answers to generate", flush=True)
    with open(OUT, "a") as f:
        for i, (model, it) in enumerate(todo, 1):
            t0 = time.time()
            out = ollama.chat(model=model,
                              messages=[{"role": "system", "content": SYSTEM},
                                        {"role": "user", "content": it["query"]}],
                              options={"temperature": 0.0, "num_predict": MAX_TOKENS})["message"]["content"]
            correct, review = grade(it, out)
            f.write(json.dumps({"eval_id": it["eval_id"], "model": model, "label": it["label"],
                                "language": it["language"], "source": it["source"],
                                "reference_answer": it["reference_answer"],
                                "final_answer": final_answer(out), "correct": correct,
                                "needs_review": review, "seconds": round(time.time() - t0, 1),
                                "output": out}, ensure_ascii=False) + "\n")
            f.flush()  # one line per answer: watchable live and resumable
            print(f"[{i}/{len(todo)}] {model:11} {it['eval_id']} {it['label']:6} "
                  f"{'ok ' if correct else 'no '}{'(review)' if review else ''} {time.time() - t0:.0f}s", flush=True)


def summarize():
    """Solve rate per tier model per gold label; written to the ledger."""
    rows = [json.loads(line) for line in open(OUT)]
    # Apply the hand-checked verdicts (see tier_check/review_v1.py for why).
    sys.path.insert(0, str(OUT.parent))
    from review_v1 import OVERRIDES
    for r in rows:
        verdict = OVERRIDES.get((r["model"], r["eval_id"]))
        if verdict is not None:
            r["correct"] = verdict[0]
    table = defaultdict(lambda: [0, 0])
    for r in rows:
        cell = table[(r["model"], r["label"])]
        cell[0] += r["correct"]
        cell[1] += 1
    solve = {m: {lab: {"solved": table[(m, lab)][0], "n": table[(m, lab)][1],
                       "rate": round(table[(m, lab)][0] / table[(m, lab)][1], 3) if table[(m, lab)][1] else None}
                 for lab in LABELS} for m in MODELS}
    print(json.dumps(solve, indent=1))
    return solve, rows


if __name__ == "__main__":
    run()
    solve, rows = summarize()
    if "--ledger" in sys.argv:  # only after the hand review of flagged items
        rec = new_run("tier_check", "tinyllama-qwen3b-vs-gold-v1",
                      model={"answering_models": MODELS, "system_prompt": SYSTEM, "max_tokens": MAX_TOKENS},
                      notes="Phase 4: can each routing tier answer the items at each gold label?")
        rec["data"]["eval"] = data_ref(GOLD)
        rec["data"]["answers"] = data_ref(OUT)
        rec["compute"] = {"provider": "local", "machine": "MacBook (Apple M3, 8 GB)", "cost_usd": 0}
        rec["metrics"] = {"solve_rate": solve, "needs_review": sum(r["needs_review"] for r in rows)}
        print("ledger:", write_run(rec).relative_to(ROOT))

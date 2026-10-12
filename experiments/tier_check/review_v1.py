"""
Hand-checked verdicts for experiments/tier_check/answers_v1.jsonl.

Why this exists: the automatic grader only reads the "Final answer:" line.
tinyllama rarely follows that format, and qwen2.5:3b often reasoned to the
right answer and then wrote a stray option letter ("Final answer: B") on
questions that aren't multiple choice (the prompt's multiple-choice hint
confused it). Each listed answer was read in full and judged on its content.
Answers not listed keep the automatic verdict.

Format: (model, eval_id) -> correct (bool), with a short reason.
Reviewer: Claude (LLM).
"""

T, Q = "tinyllama", "qwen2.5:3b"

OVERRIDES = {
    # --- tinyllama: correct content without the required final line ---
    (T, "e0065"): (True, "names the Netherlands"),
    (T, "e0095"): (True, "1.5 = 3/2, though the reasoning is wrong"),
    (T, "e0099"): (True, "(E) Hyperbola"),
    (T, "e0109"): (True, "Tuesday"),
    (T, "e0113"): (True, "No"),
    (T, "e0185"): (True, "thank you"),
    (T, "e0187"): (True, "pães"),
    (T, "e0216"): (True, "10"),
    (T, "e0287"): (True, "states option A's content"),
    (T, "e0305"): (True, "63"),
    (T, "e0325"): (True, "小红"),
    (T, "e0329"): (True, "no A is C"),
    (T, "e0331"): (True, "option B"),
    # --- tinyllama: automatic false positive ---
    (T, "e0100"): (False, "'3' matched inside unrelated output"),
    # --- qwen2.5:3b: right reasoning, stray letter as final line ---
    (Q, "e0054"): (True, "鬼佬 = gweilo"),
    (Q, "e0092"): (True, "not prime, 7 x 13"),
    (Q, "e0093"): (True, "1251"),
    (Q, "e0094"): (True, "sqrt(53) cannot be simplified"),
    (Q, "e0097"): (True, "84"),
    (Q, "e0098"): (True, "1800"),
    (Q, "e0100"): (True, "r = 3"),
    (Q, "e0108"): (True, "0.5 is bigger"),
    (Q, "e0112"): (True, "umbrella"),
    (Q, "e0114"): (True, "$0.05"),
    (Q, "e0118"): (True, "draws from the 'mixed' box, correct method"),
    (Q, "e0183"): (True, "'Vamos ao cinema amanhã' is a valid correction"),
    (Q, "e0203"): (True, "x = ±2"),
    (Q, "e0204"): (True, "25 L, R$ 150"),
    (Q, "e0213"): (True, "0,5"),
    (Q, "e0219"): (True, "R$ 0,05"),
    (Q, "e0222"): (True, "no"),
    (Q, "e0289"): (True, "难过 given as an answer"),
    (Q, "e0303"): (True, "120"),
    (Q, "e0304"): (True, "30"),
    (Q, "e0305"): (True, "63"),
    (Q, "e0306"): (True, "25"),
    (Q, "e0312"): (True, "12"),
    (Q, "e0315"): (True, "42"),
    (Q, "e0327"): (True, "伞"),
    (Q, "e0328"): (True, "0.05 元"),
    (Q, "e0333"): (True, "draws from 混合, correct relabeling"),
}

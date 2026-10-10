"""
Gold-label decisions for eval/candidates_v1.jsonl (review step of Phase 2).

Each candidate gets a label under docs/labeling_rubric.md. Kept as code (not
edited into the JSONL by hand) so every decision, and every place where it
overrides the dataset's prior, is visible in one diff-able file.

Format: cand_id -> label, or (label, note) when the decision needs a reason,
or (label, note, domain) when the reporting domain is changed too.
Notes marked "torn" set ambiguous=True (rubric: when torn, pick the higher).
Reviewer: Claude (LLM), pending human spot-check by the project owner.
"""

E, M, H = "EASY", "MEDIUM", "HARD"

REVIEW = {
    # --- ARC-Easy: mostly single-fact science recall ---
    "c0000": E, "c0001": (E, "answer stated in the question text"),
    "c0002": (M, "requires an inference, not recall"), "c0003": E, "c0004": E, "c0005": E,
    "c0006": E, "c0007": E, "c0008": E, "c0009": E, "c0010": E, "c0011": E,
    # --- ARC-Challenge: the "challenge" split is harder for retrieval systems,
    # not necessarily deeper reasoning; most items are still one fact ---
    "c0012": (E, "prior MEDIUM; one fact (noon = shortest shadow)"),
    "c0013": (E, "prior MEDIUM; recall"), "c0014": (E, "prior MEDIUM; recall"),
    "c0015": (M, "must check every option (EXCEPT question)"), "c0016": M,
    "c0017": (E, "prior MEDIUM; recall"), "c0018": (E, "prior MEDIUM; recall"),
    "c0019": (E, "prior MEDIUM; recall"), "c0020": (M, "concentration reasoning"),
    "c0021": (E, "prior MEDIUM; recall"), "c0022": (M, "two plates, rates add: a step to get right"),
    "c0023": (E, "prior MEDIUM; recall"),
    # --- Natural Questions: single-hop recall ---
    "c0024": E, "c0025": E, "c0026": E, "c0027": E, "c0028": E, "c0029": E, "c0030": E, "c0031": E,
    "c0032": (M, "prior EASY; asks for an explanation with examples"),
    "c0033": E, "c0034": E, "c0035": E, "c0036": E, "c0037": E, "c0038": E,
    # --- HotpotQA: two facts must be combined -> MEDIUM, unless one hop suffices ---
    "c0039": M, "c0040": M, "c0041": M, "c0042": M, "c0043": M,
    "c0044": (E, "prior MEDIUM; really single-hop ('gweilo')"), "c0045": M,
    "c0046": (E, "prior MEDIUM; really single-hop (Nowitzki)"), "c0047": M, "c0048": M,
    "c0049": M, "c0050": M,
    # --- GSM8K: a few arithmetic steps ---
    "c0051": M, "c0052": M, "c0053": M, "c0054": M, "c0055": M, "c0056": M, "c0057": M,
    "c0058": M, "c0059": M, "c0060": M, "c0061": M, "c0062": M,
    # --- MATH-500: level is a hint; judged per problem ---
    "c0063": M, "c0064": M, "c0065": M, "c0066": M,
    "c0067": (E, "prior MEDIUM; one division"), "c0068": M,
    "c0069": (M, "prior HARD; small enumeration"), "c0070": H,
    "c0071": (M, "prior HARD; one binomial coefficient"), "c0072": (M, "prior HARD; right-triangle ratio"),
    "c0073": H, "c0074": H, "c0075": (M, "prior HARD; sum then mod"),
    "c0076": (M, "prior HARD; median = 3^7/27"), "c0077": H,
    "c0078": (E, "prior HARD (level 4); 53 is prime, nothing to simplify"),
    "c0079": (M, "prior HARD; extreme points give the max slope"),
    "c0080": (M, "prior HARD; count divisors of 24"), "c0081": H,
    "c0082": (M, "prior HARD; geometric sum formula"),
    # --- MBPP: short Python functions ---
    "c0083": M, "c0084": (E, "one-liner"), "c0085": (E, "len()"),
    "c0086": (H, "dynamic programming with an extra constraint"), "c0087": M,
    "c0088": (E, "simple loop or recursion"), "c0089": M, "c0090": M,
    "c0091": (E, "one-liner"), "c0092": (E, "simple loop"), "c0093": M, "c0094": M,
    # --- Dolly creative_writing (category is a task type, not a difficulty) ---
    "c0095": (H, "persuasive argument with trade-offs, planned output"),
    "c0096": M,
    "c0097": (M, "standard step list", "advice"),
    "c0098": (M, "explanation", "facts"),
    "c0099": (M, "small reasoning about the dialogue", "reasoning"),
    "c0100": M, "c0101": M,
    "c0102": (M, "explanation", "facts"),
    "c0103": (H, "contested policy question; needs balanced analysis", "reasoning"),
    "c0104": (E, "casual one-line reply", "advice"),
    "c0105": M, "c0106": (M, "", "advice"),
    # --- Dolly brainstorming ---
    "c0107": (M, "several facts to recall", "facts"), "c0108": (E, "simple list", "advice"),
    "c0109": (M, "", "advice"), "c0110": (M, "", "advice"), "c0111": (M, "", "advice"),
    "c0112": (E, "simple list", "advice"),
    # --- Dolly open_qa: recall ---
    "c0113": E, "c0114": E, "c0115": E, "c0116": E, "c0117": E, "c0118": E, "c0119": E, "c0120": E,
    # --- Dolly general_qa ---
    "c0121": M, "c0122": (E, "", "facts"), "c0123": M, "c0124": (M, "standard multi-step guide"),
    "c0125": (M, "short explanation", "facts"), "c0126": M, "c0127": (E, "", "facts"),
    "c0128": E, "c0129": M, "c0130": (M, "pairing rationale"),
    # --- Dolly classification: obvious one-step sorting ---
    "c0131": E, "c0132": E, "c0133": E, "c0134": E, "c0135": E,
    # --- Dolly summarization (context provided in the query) ---
    "c0136": M, "c0137": M, "c0138": (E, "definition is in the text"), "c0139": E, "c0140": E,
    "c0141": (E, "extract a list from the text"),
    # --- MGSM zh: a few arithmetic steps ---
    "c0142": M, "c0143": M, "c0144": M, "c0145": M, "c0146": M, "c0147": M, "c0148": M,
    "c0149": M, "c0150": M, "c0151": M, "c0152": M, "c0153": M,
    # --- C-Eval middle-school math ---
    "c0154": M, "c0155": M, "c0156": (E, "recall: triangles are rigid"), "c0157": M,
    # --- C-Eval high-school math ---
    "c0158": (H, "torn M/H: derivative, then phase shift and scaling"),
    "c0159": (H, "casework combinatorics"), "c0160": (M, "geometric probability, standard"),
    "c0161": H,
    # --- C-Eval advanced math ---
    "c0162": H, "c0163": H, "c0164": H, "c0165": H,
    # --- C-Eval middle-school history: recall ---
    "c0166": E, "c0167": E, "c0168": E, "c0169": E,
    # --- C-Eval high-school physics ---
    "c0170": (M, "check four separate claims"), "c0171": E, "c0172": M,
    "c0173": (H, "torn M/H: river-crossing calculations for every option"),
    # --- C-Eval college programming ---
    "c0174": E, "c0175": E, "c0176": (M, "trace C++ operator overloading"), "c0177": E,
    # --- C-Eval logic ---
    "c0178": M, "c0179": (H, "torn M/H: necessary-assumption analysis over 3 statements"),
    "c0180": M, "c0181": M, "c0182": (H, "torn M/H: match argument structure across options"),
}

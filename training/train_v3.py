"""
Phase 6: fine-tune a router classifier on the v3 data, on Modal.

One script, two runs, identical except for the base model (the controlled
comparison agreed for the portfolio):
    modal run training/train_v3.py --base tinyllama
    modal run training/train_v3.py --base qwen3

What changed versus training/modal_train.py, and why (see analysis/retune_audit.md):

| old problem (audit)                                  | fix here                                              |
|------------------------------------------------------|-------------------------------------------------------|
| Trained on stale files left on a Modal volume        | Data is sent with the call and hashed inside the job  |
| Loss on query + label tokens (eval_loss meaningless) | Loss on the label tokens only (prompt masked to -100) |
| Checkpoint picked on 60 paraphrased valid rows       | Picked on macro-F1 over all 912 independent valid rows|
| eval_accuracy never reached the logs                 | Label metrics are logged at every evaluation          |
| Train prompt != serving prompt                       | Trains on exactly what Ollama renders for the backend |
| 4-bit base + merge problems for Ollama               | bf16 base (small models fit easily), plain PEFT merge |
| Unsloth / TRL API drift broke runs                   | Plain transformers Trainer + PEFT, own label masking  |

eval-v1 is NEVER used for any training decision. After training, the job
scores it once with the final model (a diagnostic). The official score is
measured later on the Mac, through Ollama and the real backend code path.
"""

import hashlib
import json
import time
from pathlib import Path

import modal

BASES = {
    # Both are instruction-tuned versions, so the comparison is like-for-like.
    "tinyllama": "TinyLlama/TinyLlama-1.1B-Chat-v1.0",
    "qwen3": "Qwen/Qwen3-1.7B",
}
LABELS = ("EASY", "MEDIUM", "HARD")
TIER = {label: i for i, label in enumerate(LABELS)}
GPU = "A100-80GB"

CONFIG = {
    "lora_r": 16, "lora_alpha": 32, "lora_dropout": 0.05,
    "target_modules": ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    "learning_rate": 2e-4, "lr_scheduler": "cosine", "warmup_ratio": 0.03,
    "epochs": 3, "batch_size": 16, "grad_accum": 2,      # effective batch 32
    "max_query_tokens": 512,  # long pasted queries are cut; the start carries the request
    "eval_every_steps": 100, "seed": 42,
    "select_by": "eval_macro_f1",  # balances classes, so HARD recall can't be sacrificed
}


def build_prompt(query: str) -> str:
    """
    Exactly the text Ollama renders today: Modelfile TEMPLATE
    "### Query:\\n{{ .Prompt }}\\n\\n### Label:\\n" filled with the backend's
    user message "<query>\\n{query}\\n</query>" (the system prompt is dropped by
    that template). Training on the serving format removes the train/serve
    mismatch the audit found.
    """
    return f"### Query:\n<query>\n{query}\n</query>\n\n### Label:\n"


# Pinned to the exact versions the whole pipeline was smoke-tested with on a
# Mac (see smoke mode below). The first unpinned run broke on a renamed
# TrainingArguments option; pinning keeps the Mac test and the GPU run in sync.
PINNED = ["torch==2.14.1", "transformers==5.19.0", "peft==0.21.2", "accelerate==1.15.0",
          "datasets==5.1.0", "safetensors==0.8.0"]
image = modal.Image.debian_slim(python_version="3.12").pip_install(*PINNED)


def merge_full_precision(base_id: str, adapter_dir, out_dir=None):
    """
    Merge a LoRA adapter into its base model in float32 and (optionally) save it.

    Why a separate merge from the saved adapter: the first v3 runs merged the
    in-memory model at the end of training, and the merged TinyLlama answered
    "Easy"/"EASELY" instead of the trained "EASY", although the unmerged model
    was exact. Merging the saved adapter afresh gave 100% exact labels on 60
    validation probes for both models, in float32 and even in bf16
    (remerge() report), so bf16 rounding was ruled out; a post-mortem of the
    down_proj layers found the old merge's update nearly intact, so the exact
    mechanism remains unidentified. Saving in float32 keeps full precision
    until Ollama's own 8-bit conversion.
    """
    import torch
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, AutoTokenizer

    base = AutoModelForCausalLM.from_pretrained(base_id, dtype=torch.float32)
    merged = PeftModel.from_pretrained(base, str(adapter_dir)).merge_and_unload()
    tok = AutoTokenizer.from_pretrained(base_id)
    if out_dir is not None:
        merged.save_pretrained(out_dir, safe_serialization=True)
        tok.save_pretrained(out_dir)
    return merged, tok
models_vol = modal.Volume.from_name("routejudge-models-v3", create_if_missing=True)
hf_cache = modal.Volume.from_name("routejudge-hf-cache", create_if_missing=True)
app = modal.App("routejudge-train-v3", image=image)


@app.function(gpu=GPU, timeout=90 * 60,
              volumes={"/models": models_vol, "/root/.cache/huggingface": hf_cache})
def train(base_key: str, run_name: str, train_rows: list, valid_rows: list, eval_rows: list,
          smoke: bool = False) -> dict:
    """
    smoke=True runs the identical code path locally on CPU with a tiny random
    model and a few steps (via train.local(...)), so API breaks surface on the
    Mac for free instead of on a paid GPU.
    """
    import re
    import tempfile

    import torch
    import transformers
    import peft
    from peft import LoraConfig, get_peft_model
    from transformers import (AutoModelForCausalLM, AutoTokenizer, DataCollatorForSeq2Seq,
                              Trainer, TrainingArguments)
    from datasets import Dataset

    t0 = time.time()
    torch.manual_seed(CONFIG["seed"])
    base = BASES[base_key]
    out_root = Path("/models")
    if smoke:
        base = "hf-internal-testing/tiny-random-LlamaForCausalLM"
        out_root = Path(tempfile.mkdtemp())

    def digest(rows):
        return hashlib.sha256(json.dumps(rows, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

    tok = AutoTokenizer.from_pretrained(base)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    def cut(query):
        ids = tok(query, add_special_tokens=False)["input_ids"]
        return query if len(ids) <= CONFIG["max_query_tokens"] else tok.decode(ids[:CONFIG["max_query_tokens"]])

    # ---- Tokenize with the prompt masked: loss only on "LABEL<eos>" ----
    def encode(row):
        prompt = build_prompt(cut(row["query"]))
        prompt_ids = tok(prompt)["input_ids"]
        full_ids = tok(prompt + row["label"])["input_ids"] + [tok.eos_token_id]
        # The prompt ends with a newline, so its tokens are a prefix of the full
        # sequence; checking it guards against a tokenizer merging across the
        # boundary, which would silently shift the mask.
        assert full_ids[:len(prompt_ids)] == prompt_ids, "prompt/label token boundary mismatch"
        return {"input_ids": full_ids, "attention_mask": [1] * len(full_ids),
                "labels": [-100] * len(prompt_ids) + full_ids[len(prompt_ids):]}

    train_ds = Dataset.from_list(train_rows).map(encode, remove_columns=list(train_rows[0].keys()))
    valid_ds = Dataset.from_list(valid_rows).map(encode, remove_columns=list(valid_rows[0].keys()))

    model = AutoModelForCausalLM.from_pretrained(base, dtype=torch.float32 if smoke else torch.bfloat16)
    # transformers 5.x ignores pad_token_id passed to generate(); it must be on
    # the generation config (found by the local smoke test).
    model.generation_config.pad_token_id = tok.pad_token_id
    model = get_peft_model(model, LoraConfig(
        r=CONFIG["lora_r"], lora_alpha=CONFIG["lora_alpha"], lora_dropout=CONFIG["lora_dropout"],
        target_modules=CONFIG["target_modules"], task_type="CAUSAL_LM"))
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)

    # ---- Label metrics by actual generation, the way the model is served ----
    def predict(rows, batch=64):
        model.eval()
        tok.padding_side = "left"  # generation needs left padding
        preds, raws = [], []
        for i in range(0, len(rows), batch):
            prompts = [build_prompt(cut(r["query"])) for r in rows[i:i + batch]]
            enc = tok(prompts, return_tensors="pt", padding=True).to(model.device)
            with torch.no_grad():
                out = model.generate(**enc, max_new_tokens=4, do_sample=False)
            for seq in out[:, enc["input_ids"].shape[1]:]:
                text = tok.decode(seq, skip_special_tokens=True)
                # Earliest label in the output (the backend checks EASY first,
                # which favors EASY on mixed outputs; avoid that bias here).
                hits = [(m.start(), m.group(0)) for m in re.finditer("EASY|MEDIUM|HARD", text.upper())]
                preds.append(min(hits)[1] if hits else "INVALID")
                raws.append(text)
        tok.padding_side = "right"
        model.train()
        return preds, raws

    def metrics(rows, preds, prefix):
        gold = [r["label"] for r in rows]
        n = len(rows)
        out = {f"{prefix}_accuracy": sum(g == p for g, p in zip(gold, preds)) / n,
               f"{prefix}_invalid_rate": sum(p == "INVALID" for p in preds) / n}
        f1s = []
        for label in LABELS:
            tp = sum(g == label and p == label for g, p in zip(gold, preds))
            fp = sum(g != label and p == label for g, p in zip(gold, preds))
            fn = sum(g == label and p != label for g, p in zip(gold, preds))
            prec = tp / (tp + fp) if tp + fp else 0.0
            rec = tp / (tp + fn) if tp + fn else 0.0
            f1s.append(2 * prec * rec / (prec + rec) if prec + rec else 0.0)
            out[f"{prefix}_recall_{label.lower()}"] = rec
        out[f"{prefix}_macro_f1"] = sum(f1s) / len(LABELS)
        scored = [(g, p) for g, p in zip(gold, preds) if p in TIER]
        out[f"{prefix}_under_routing"] = sum(TIER[p] < TIER[g] for g, p in scored) / n
        out[f"{prefix}_over_routing"] = sum(TIER[p] > TIER[g] for g, p in scored) / n
        return {k: round(v, 4) for k, v in out.items()}

    class LabelEvalTrainer(Trainer):
        """Adds generation-based label metrics to every evaluation.

        The old run injected accuracy from a callback that fires *after*
        Trainer logs, so it never reached the logs. Here the metrics are
        computed inside evaluate(), logged, and returned, so they are both
        recorded and used for checkpoint selection.
        """

        def evaluate(self, eval_dataset=None, ignore_keys=None, metric_key_prefix="eval"):
            out = super().evaluate(eval_dataset, ignore_keys, metric_key_prefix)
            preds, _ = predict(valid_rows)
            extra = metrics(valid_rows, preds, metric_key_prefix)
            self.log(extra)
            out.update(extra)
            return out

    every = 2 if smoke else CONFIG["eval_every_steps"]
    args = TrainingArguments(
        output_dir=str(out_root / "runs" / run_name / "checkpoints"),
        per_device_train_batch_size=CONFIG["batch_size"], per_device_eval_batch_size=32,
        gradient_accumulation_steps=CONFIG["grad_accum"], num_train_epochs=CONFIG["epochs"],
        max_steps=4 if smoke else -1,
        learning_rate=CONFIG["learning_rate"], lr_scheduler_type=CONFIG["lr_scheduler"],
        # transformers 5.x: a float warmup_steps in [0, 1) is a ratio of total steps
        # (warmup_ratio was removed, which broke the first unpinned run).
        warmup_steps=CONFIG["warmup_ratio"], bf16=not smoke, use_cpu=smoke, logging_steps=10,
        eval_strategy="steps", eval_steps=every,
        save_strategy="steps", save_steps=every, save_total_limit=2,
        load_best_model_at_end=True, metric_for_best_model=CONFIG["select_by"], greater_is_better=True,
        report_to="none", seed=CONFIG["seed"],
        train_sampling_strategy="group_by_length",  # batches of similar length: less padding, faster
    )
    trainer = LabelEvalTrainer(model=model, args=args, train_dataset=train_ds, eval_dataset=valid_ds,
                               data_collator=DataCollatorForSeq2Seq(tok, padding=True, label_pad_token_id=-100))
    trainer.train()

    # ---- Final scores with the selected checkpoint ----
    valid_preds, _ = predict(valid_rows)
    final_valid = metrics(valid_rows, valid_preds, "valid")
    # Diagnostic only: scored once, after every training decision was made.
    eval_preds, eval_raws = predict(eval_rows)
    final_eval = metrics(eval_rows, eval_preds, "evalv1_injob")

    # ---- Merge LoRA into the base and save for Ollama ----
    out_dir = out_root / "runs" / run_name
    model.save_pretrained(out_dir / "adapter")
    state = trainer.state  # keep the training history; the model itself is freed below
    # Merge from the saved adapter in float32 (see merge_full_precision).
    del model, trainer
    merge_full_precision(base, out_dir / "adapter", out_dir / "merged")
    if not smoke:
        models_vol.commit()

    return {
        "base_model": base, "run_name": run_name, "gpu": GPU,
        "versions": {"transformers": transformers.__version__, "peft": peft.__version__, "torch": torch.__version__},
        "data_received": {"train_rows": len(train_rows), "valid_rows": len(valid_rows), "eval_rows": len(eval_rows),
                          "train_sha256": digest(train_rows), "valid_sha256": digest(valid_rows),
                          "eval_sha256": digest(eval_rows)},
        "trainable_params": trainable, "config": CONFIG,
        "best_checkpoint": state.best_model_checkpoint, "best_metric": state.best_metric,
        "log_history": state.log_history,
        "final_valid": final_valid, "final_evalv1_injob": final_eval,
        "evalv1_predictions": [{"eval_id": r["eval_id"], "gold": r["label"], "pred": p, "raw": raw}
                               for r, p, raw in zip(eval_rows, eval_preds, eval_raws)],
        "model_dir_on_volume": f"/runs/{run_name}/merged", "minutes": round((time.time() - t0) / 60, 1),
    }


@app.local_entrypoint()
def main(base: str):
    import sys
    from datetime import datetime
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root))
    from experiments.ledger import data_ref, new_run, write_run

    def load(path):
        return [json.loads(line) for line in open(path)]

    train_path, valid_path = root / "data/v3/train.jsonl", root / "data/v3/valid.jsonl"
    eval_path = root / "eval/gold_v1.jsonl"
    keep = ("query", "label")  # the model sees only the query; label is the target
    train_rows = [{k: r[k] for k in keep} for r in load(train_path)]
    valid_rows = [{k: r[k] for k in keep} for r in load(valid_path)]
    eval_rows = [{k: r[k] for k in ("eval_id", "query", "label")} for r in load(eval_path)]
    run_name = f"{base}-v3-{datetime.now():%Y%m%d-%H%M%S}"
    print(f"{run_name}: {len(train_rows)} train / {len(valid_rows)} valid -> {GPU}", flush=True)

    res = train.remote(base, run_name, train_rows, valid_rows, eval_rows)

    preds = res.pop("evalv1_predictions")
    pred_dir = root / "experiments" / "predictions"
    pred_dir.mkdir(parents=True, exist_ok=True)
    run = new_run("train", run_name, model={"base": res["base_model"], "versions": res["versions"],
                                             "trainable_params": res["trainable_params"],
                                             "volume_path": res["model_dir_on_volume"]},
                  config=res["config"],
                  notes="Phase 6 training run. Selection on valid macro-F1; eval-v1 scored once in-job as a diagnostic.")
    run["data"] = {"train": data_ref(train_path), "valid": data_ref(valid_path), "eval": data_ref(eval_path),
                   "received_in_job": res["data_received"]}
    run["compute"] = {"provider": "modal", "gpu": res["gpu"], "minutes": res["minutes"]}
    run["metrics"] = {"best_checkpoint": res["best_checkpoint"], "best_valid_macro_f1": res["best_metric"],
                      "final_valid": res["final_valid"], "final_evalv1_injob": res["final_evalv1_injob"],
                      "log_history": res["log_history"]}
    path = write_run(run)
    with open(pred_dir / f"{run['run_id']}_injob.jsonl", "w") as f:
        for p in preds:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    print("valid:", json.dumps(res["final_valid"]))
    print("eval-v1 (in-job diagnostic):", json.dumps(res["final_evalv1_injob"]))
    print("ledger:", path.relative_to(root))
    print(f"download: modal volume get routejudge-models-v3 {res['model_dir_on_volume']} models/{run_name}")


# ============================================================================
# Re-merge already trained adapters in full precision (CPU only, no GPU).
#   modal run training/train_v3.py::remerge_main --base tinyllama --run-name <run>
# ============================================================================
@app.function(cpu=8, memory=32768, timeout=45 * 60,
              volumes={"/models": models_vol, "/root/.cache/huggingface": hf_cache})
def remerge(base_key: str, run_name: str, probe_rows: list, smoke: bool = False) -> dict:
    """
    Fixes the v3 models merged in bf16, and proves the diagnosis while doing it:
    the same probe questions are labeled by (a) the adapter on top of the base,
    unmerged, (b) the float32 merge, and (c) a merge done *in* bf16, like the
    first training runs did. A local test already showed that storing an
    fp32-merged model as bf16 is fine: the damage comes from the merge
    arithmetic itself, where base weights sit exactly on bf16's grid and an
    update smaller than half a grid step rounds straight back to the original.
    """
    import tempfile

    import torch
    from transformers import AutoModelForCausalLM

    base = BASES[base_key]
    run_dir = Path("/models/runs") / run_name
    if smoke:  # local test: tiny random model + a freshly made random adapter
        from peft import LoraConfig, get_peft_model
        base = "hf-internal-testing/tiny-random-LlamaForCausalLM"
        run_dir = Path(tempfile.mkdtemp())
        m = get_peft_model(AutoModelForCausalLM.from_pretrained(base),
                           LoraConfig(r=4, target_modules=["q_proj", "v_proj"], task_type="CAUSAL_LM"))
        m.save_pretrained(run_dir / "adapter")

    def exact_rate(model, tok):
        model.eval()
        exact, outputs = 0, []
        for r in probe_rows:
            enc = tok(build_prompt(r["query"]), return_tensors="pt")
            with torch.no_grad():
                out = model.generate(**enc, max_new_tokens=4, do_sample=False)
            text = tok.decode(out[0][enc["input_ids"].shape[1]:], skip_special_tokens=True).strip()
            exact += text in LABELS  # case-sensitive: "Easy" or "EASELY" don't count
            outputs.append(text)
        return round(exact / len(probe_rows), 4), outputs[:10]

    from peft import PeftModel
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(base)
    unmerged = PeftModel.from_pretrained(AutoModelForCausalLM.from_pretrained(base, dtype=torch.float32),
                                         str(run_dir / "adapter"))
    report = {"adapter_unmerged_fp32": exact_rate(unmerged, tok)}
    del unmerged

    merged, tok = merge_full_precision(base, run_dir / "adapter", run_dir / "merged_fp32")
    report["merged_fp32"] = exact_rate(merged, tok)
    del merged
    bf16_merge = PeftModel.from_pretrained(AutoModelForCausalLM.from_pretrained(base, dtype=torch.bfloat16),
                                           str(run_dir / "adapter")).merge_and_unload()
    report["merged_in_bf16_like_first_runs"] = exact_rate(bf16_merge, tok)
    if not smoke:
        models_vol.commit()
    return {"report": report, "saved_to": f"/runs/{run_name}/merged_fp32", "probe_rows": len(probe_rows)}


@app.local_entrypoint()
def remerge_main(base: str, run_name: str):
    import random
    root = Path(__file__).resolve().parents[1]
    # 60 validation questions as probes (never eval-v1), seeded so reruns match.
    rows = [json.loads(line) for line in open(root / "data/v3/valid.jsonl")]
    probes = [{"query": r["query"]} for r in random.Random(0).sample(rows, 60)]
    res = remerge.remote(base, run_name, probes)
    print(json.dumps(res, indent=1, ensure_ascii=False))
    print(f"download: modal volume get routejudge-models-v3 {res['saved_to']}/ models/<dir>/")


# ============================================================================
# Export a merged model to GGUF q8_0 for Ollama (CPU only).
#   modal run training/train_v3.py::export_main --base qwen3 --run-name <run>
# ============================================================================
# llama.cpp's converter turns the Hugging Face folder into the GGUF format that
# Ollama runs. Converting on Modal means downloading ~1.2-1.8 GB instead of the
# 4.4-6.9 GB float32 folders (~2 MB/s from the volume). q8_0 is the same
# 8-bit format `ollama create --quantize q8_0` would produce locally.
gguf_image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("git")
    .run_commands("git clone --depth 1 https://github.com/ggml-org/llama.cpp /llama.cpp",
                  "cd /llama.cpp && git rev-parse HEAD > /llama.cpp.commit")
    .pip_install(*PINNED, "sentencepiece", "protobuf", "numpy")
    .run_commands("pip install /llama.cpp/gguf-py")
)


@app.function(image=gguf_image, cpu=8, memory=32768, timeout=45 * 60,
              volumes={"/models": models_vol, "/root/.cache/huggingface": hf_cache})
def export_gguf(base_key: str, run_name: str) -> dict:
    import subprocess

    import torch
    from huggingface_hub import snapshot_download
    from safetensors import safe_open

    run_dir = Path("/models/runs") / run_name
    out = run_dir / "model-q8_0.gguf"
    subprocess.run(["python", "/llama.cpp/convert_hf_to_gguf.py", str(run_dir / "merged_fp32"),
                    "--outtype", "q8_0", "--outfile", str(out)], check=True)
    sha = hashlib.sha256(out.read_bytes()).hexdigest()

    # Post-mortem of the broken first merge (the "EASELY" model): how much of
    # the LoRA update did it keep, compared with the fixed fp32 merge?
    def tensors(folder):
        files = list(Path(folder).glob("*.safetensors"))
        return {k: f for f in files for k in safe_open(str(f), "pt").keys()}

    def get(index, key):
        with safe_open(str(index[key]), "pt") as s:
            return s.get_tensor(key).float()

    base_idx = tensors(snapshot_download(BASES[base_key]))
    old_idx, new_idx = tensors(run_dir / "merged"), tensors(run_dir / "merged_fp32")
    layers = [k for k in new_idx if k.endswith(("q_proj.weight", "down_proj.weight"))][::6][:6]
    post_mortem = {}
    for k in layers:
        b, o, n = get(base_idx, k), get(old_idx, k), get(new_idx, k)
        d_new, d_old = n - b, o - b
        post_mortem[k] = {
            "update_kept_ratio": round((d_old.norm() / d_new.norm()).item(), 3),
            "direction_cosine": round(torch.nn.functional.cosine_similarity(
                d_old.flatten(), d_new.flatten(), dim=0).item(), 3),
            "old_merge_changed_weights_pct": round(100 * (d_old != 0).float().mean().item(), 2),
        }
    models_vol.commit()
    return {"gguf": f"/runs/{run_name}/model-q8_0.gguf", "gguf_sha256": sha,
            "gguf_bytes": out.stat().st_size, "llama_cpp_commit": Path("/llama.cpp.commit").read_text().strip(),
            "post_mortem_old_merge": post_mortem}


@app.local_entrypoint()
def export_main(base: str, run_name: str):
    res = export_gguf.remote(base, run_name)
    print(json.dumps(res, indent=1))

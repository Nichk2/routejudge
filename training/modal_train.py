# ============================================================================
# training/modal_train.py
# ============================================================================
"""
Purpose: Fine-tune TinyLlama with QLORA on Modal.

What this script does:
1. Loads the training data (train.jsonl, valid.jsonl)
2. Sets up TinyLlama with 4-bit quantization
3. Adds LoRA adapters for QLORA
4. Trains the model on 2,684 examples
5. Saves the best model based on validation accuracy

Why we use Modal:
- A100 GPU is 3x faster than T4 (Colab)
- No disconnections (reliable)
- Persistent storage (no manual uploads)
- One-command execution

What QLORA does:
- Quantizes the model to 4-bit (reduces memory)
- Trains only small adapters (fast)
- Preserves the base model quality
"""

import json
import os
from pathlib import Path

import modal
from modal import Image, Volume, Secret

# ============================================================================
# Step 1: Define the Container Image
# ============================================================================
"""
We define what packages the container needs.
Modal builds this image and runs it on the A100 GPU.
"""

# Don't pin torch: unsloth's own metadata already constrains it to >=2.4,<2.11,
# and pip resolves that constraint together with transformers/torchao/unsloth in
# this single call. Pinning torch by hand here has repeatedly drifted behind
# whatever torchao version transformers/unsloth pull in (torchao keeps needing
# newer torch internals - int1..int7 dtypes, then Int4WeightOnlyConfig, then
# torch.utils._pytree.register_constant) - let the resolver keep them in sync.
image = Image.debian_slim(python_version="3.10").pip_install(
    "transformers<5",
    "datasets",
    "peft",
    "trl",
    "unsloth",
    "accelerate",
    "bitsandbytes",
    "scikit-learn",
)

# ============================================================================
# Step 2: Define Persistent Volumes
# ============================================================================
"""
We use persistent volumes to store data and models.
This means we don't have to upload data every time.
"""

# Volume for training data (Modal 1.x: from_name replaces Volume.persisted)
data_volume = Volume.from_name("routejudge-data", create_if_missing=True)

# Volume for trained models
model_volume = Volume.from_name("routejudge-models", create_if_missing=True)

# ============================================================================
# Step 3: Define the Modal App
# ============================================================================
"""
The app is the container that runs on Modal.
It uses the image and volumes we defined.
"""

app = modal.App("routejudge-trainer", image=image)

# ============================================================================
# Step 4: The Training Function
# ============================================================================
"""
This is the main training function.
It runs on the A100 GPU in Modal's cloud.
"""

@app.function(
    gpu="A100",  # Use an A100 GPU (40GB VRAM)
    volumes={
        "/data": data_volume,
        "/models": model_volume,
    },
    timeout=3600,  # 1 hour max (training takes ~10 minutes)
    memory=8192,   # 8GB RAM (more than enough)
)
def train_model():
    """
    Main training function.
    This runs on Modal's A100 GPU.
    
    Steps:
    1. Load and prepare data
    2. Set up TinyLlama with 4-bit quantization
    3. Add LoRA adapters
    4. Train the model
    5. Save the best model
    """
    
    import json
    import re
    import random
    import torch
    from unsloth import FastLanguageModel
    from datasets import load_dataset, concatenate_datasets
    from transformers import TrainingArguments, TrainerCallback
    from trl import SFTTrainer
    from sklearn.metrics import accuracy_score
    import numpy as np

    # ---- Step 4.1: Load Data ----
    """
    Load the training and validation data from persistent storage.
    """
    print("📂 Loading data...")

    # Load the data from the persistent volume
    dataset = load_dataset(
        "json",
        data_files={
            "train": "/data/train.jsonl",
            "validation": "/data/valid.jsonl",
        }
    )
    # Drop optional first-line {"_doc": "..."} file headers (not training rows)
    dataset = dataset.filter(lambda ex: "query" in ex and bool(ex["query"]))

    print(f"   Train: {len(dataset['train'])} examples")
    print(f"   Validation: {len(dataset['validation'])} examples")

    # ---- Step 4.1b: Balance the Training Set ----
    """
    The raw training data is skewed toward MEDIUM/EASY (HARD is only ~24%).
    A prior run trained on this imbalance collapsed to predicting MEDIUM for
    almost everything and rarely produced a valid label at all for HARD
    queries. Oversample the minority classes (by duplicating random examples)
    up to the majority class count so the model sees each label equally often.
    Validation stays untouched so eval metrics reflect the true distribution.
    """
    print("\n⚖️  Balancing training set by label...")
    labels = dataset["train"].unique("label")
    counts = {l: len(dataset["train"].filter(lambda x: x["label"] == l)) for l in labels}
    print(f"   Before: {counts}")
    max_count = max(counts.values())
    balanced_parts = []
    for l in labels:
        subset = dataset["train"].filter(lambda x: x["label"] == l)
        repeats, remainder = divmod(max_count, len(subset))
        parts = [subset] * repeats
        if remainder:
            parts.append(subset.shuffle(seed=42).select(range(remainder)))
        balanced_parts.append(concatenate_datasets(parts))
    dataset["train"] = concatenate_datasets(balanced_parts).shuffle(seed=42)
    print(f"   After: {len(dataset['train'])} examples, {max_count} per label")

    # ---- Step 4.2: Format the Data ----
    """
    Format the data for training.
    The model expects text in a specific format.
    """
    def format_example(ex):
        """Format a single example for training."""
        return {
            "text": f"### Query:\n{ex['query']}\n\n### Label:\n{ex['label']}"
        }

    # Apply the formatting to all examples
    dataset = dataset.map(format_example)

    # Show a sample
    print("\n📝 Sample formatted example:")
    print(dataset["train"][0]["text"])
    
    # ---- Step 4.3: Setup TinyLlama with QLORA ----
    """
    Load TinyLlama with 4-bit quantization.
    This reduces memory usage from 2GB to 500MB.
    """
    print("\n🔄 Setting up TinyLlama with QLORA...")
    
    # Load Unsloth's pre-quantized TinyLlama (4-bit). Model id must exist on HF —
    # "unsloth/tinyllama-1.1b" is not a valid repo and causes "No config file found".
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name="unsloth/tinyllama-bnb-4bit",
        max_seq_length=512,
        dtype=None,
        load_in_4bit=True,  
    )
    
    # ---- Step 4.4: Add LoRA Adapters ----
    """
    Add LoRA adapters to the model.
    These are small trainable layers that will learn the classification task.
    """
    # r=32 (up from 16) and MLP modules added (up from attention-only): the
    # previous attention-only adapter had a first run collapse to always
    # predicting MEDIUM, especially failing HARD - the MLP layers are where
    # most of the classification decision actually lives, so q/k/v/o_proj
    # alone didn't have enough capacity to reshape it.
    model = FastLanguageModel.get_peft_model(
        model,
        r=32,  # Rank of the adapters (higher = more capacity)
        target_modules=[
            "q_proj", "k_proj", "v_proj", "o_proj",
            "gate_proj", "up_proj", "down_proj",
        ],
        lora_alpha=32,  # LoRA scaling factor (kept equal to r)
        lora_dropout=0,  # No dropout (small dataset)
        bias="none",  # No bias
        use_gradient_checkpointing="unsloth",  # Memory efficiency
        random_state=42,  # Reproducibility
    )
    
    print(f"✅ Model loaded with {model.num_parameters():,} parameters")

    # ---- Step 4.5: Setup Training ----
    """
    Configure the training parameters.
    """
    print("\n🎯 Configuring training...")

    # eval_loss is computed over every token (query + label), so it's a poor
    # proxy for what we actually care about: does the model output the right
    # label? This callback generates a real label prediction for a fixed
    # stratified sample of validation queries at every eval, computes exact-
    # match accuracy, and injects it into the metrics dict (Trainer passes
    # `metrics` into on_evaluate by reference, so mutating it here is what lets
    # metric_for_best_model="accuracy" below pick it up for checkpoint
    # selection - not just for logging).
    random.seed(42)
    val_examples = list(zip(dataset["validation"]["query"], dataset["validation"]["label"]))
    by_label = {}
    for q, l in val_examples:
        by_label.setdefault(l, []).append(q)
    sample_examples = []
    for l, queries in by_label.items():
        random.shuffle(queries)
        for q in queries[:20]:
            sample_examples.append((q, l))

    class LabelAccuracyCallback(TrainerCallback):
        # Newer transformers versions no longer pass a usable `tokenizer` kwarg
        # to callback hooks (it arrives as None) - use the tokenizer already
        # in scope from FastLanguageModel.from_pretrained() above instead.
        def on_evaluate(self, args, state, control, model=None, metrics=None, **kwargs):
            was_training = model.training
            model.eval()
            correct = 0
            for query, true_label in sample_examples:
                prompt = f"### Query:\n{query}\n\n### Label:\n"
                inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
                with torch.no_grad():
                    out = model.generate(
                        **inputs, max_new_tokens=5, do_sample=False,
                        pad_token_id=tokenizer.eos_token_id,
                    )
                text = tokenizer.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True)
                match = re.search(r"(EASY|MEDIUM|HARD)", text.upper())
                pred = match.group(1) if match else "NONE"
                if pred == true_label:
                    correct += 1
            accuracy = correct / len(sample_examples)
            print(f"📏 Label accuracy on {len(sample_examples)} stratified val examples: {accuracy:.1%}")
            if metrics is not None:
                metrics["eval_accuracy"] = accuracy
            if was_training:
                model.train()

    # Set up the trainer
    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        train_dataset=dataset["train"],
        eval_dataset=dataset["validation"],
        dataset_text_field="text",
        max_seq_length=512,
        callbacks=[LabelAccuracyCallback()],
            args=TrainingArguments(
            per_device_train_batch_size=8,  # 8 samples per batch
            gradient_accumulation_steps=2,   # Accumulate gradients (effective batch size = 16)
            warmup_steps=5,                 # Warmup steps for learning rate
            num_train_epochs=6,              # Up from 3: small dataset, more room for the larger adapter to converge
            learning_rate=2e-4,              # Learning rate for LoRA
            fp16=False,                       # Use 16-bit floating point
            bf16=True,
            logging_steps=10,                # Log every 10 steps
            eval_strategy="steps",           # Required for load_best_model_at_end
            eval_steps=50,                   # Evaluate every 50 steps
            save_strategy="steps",
            save_steps=50,                   # Save checkpoint every 50 steps
            output_dir="/models/tinyllama-router",  # Save models here
            save_total_limit=2,              # Keep only 2 best models
            load_best_model_at_end=True,     # Load best model at the end
            metric_for_best_model="accuracy",  # Select checkpoint by label accuracy, not raw token loss
            greater_is_better=True,          # Higher accuracy is better
        ),
    )

    print("✅ Training configured!")
    
    # ---- Step 4.6: Train the Model ----
    """
    Start training!
    This runs on the A100 GPU.
    """
    print("\n🚀 Starting training...")
    print("   (This will take ~5-10 minutes on A100 GPU)")
    print("-" * 50)
    
    # Train the model
    trainer.train()
    
    print("\n✅ Training complete!")
    
    # ---- Step 4.7: Save the Best Model ----
    """
    Save the best model to persistent storage.
    """
    print("\n💾 Saving the best model...")
    
    # Save the final model
    model.save_pretrained("/models/tinyllama-router/final")
    tokenizer.save_pretrained("/models/tinyllama-router/final")
    
    print("✅ Model saved to: /models/tinyllama-router/final")
    
    # ---- Step 4.8: Export for Ollama ----
    """
    Convert the model to a format Ollama can use.
    """
    print("\n📦 Preparing model for Ollama...")
    
    # Merge the LoRA adapters with the base model.
    # Must use Unsloth's merge helper, not plain PEFT merge_and_unload(): the base
    # model is bitsandbytes 4-bit quantized, and merge_and_unload() doesn't
    # dequantize it, leaving raw uint8 tensors that Ollama's GGUF converter
    # rejects with "unknown data type: U8". save_pretrained_merged(..., "merged_16bit")
    # dequantizes to fp16 before merging.
    model.save_pretrained_merged(
        "/models/tinyllama-router/merged", tokenizer, save_method="merged_16bit"
    )
    
    print("✅ Merged model saved to: /models/tinyllama-router/merged")
    
    # ---- Step 4.9: Summary ----
    """
    Print a summary of what was accomplished.
    """
    print("\n📊 Training Summary:")
    print("=" * 50)
    
    print(f"   Model: TinyLlama (1.1B)")
    print(f"   Training examples: {len(dataset['train'])}")
    print(f"   Validation examples: {len(dataset['validation'])}")
    print(f"   Epochs: 6")
    
    # Get the final loss from training
    if trainer.state.log_history:
        final_loss = trainer.state.log_history[-1].get('loss', 'N/A')
        print(f"   Final training loss: {final_loss}")
    
    print("\n🎉 Model training complete!")
    print("   Location: /models/tinyllama-router/final")
    print("   Merged: /models/tinyllama-router/merged")
    
    return {"status": "success", "model_path": "/models/tinyllama-router/final"}

# ============================================================================
# Step 4b: Remerge-only Function (fixes an already-trained adapter without retraining)
# ============================================================================
"""
Reloads the fp16 (non-quantized) base model plus the already-trained LoRA
adapter from /models/tinyllama-router/final, and merges them with plain
transformers/peft. Use this to fix a /models/tinyllama-router/merged that
fails Ollama's GGUF conversion with "unknown data type: U8" - no need to
rerun the full training loop.

Two approaches were tried and rejected before this one:
1. Plain PEFT model.merge_and_unload() on the 4-bit bitsandbytes base (the
   original approach): doesn't dequantize, leaves raw uint8 tensors in the
   merged output, which Ollama's GGUF converter can't read.
2. Unsloth's model.save_pretrained_merged(..., save_method="merged_16bit"):
   hits a bug in unsloth_zoo's merge routine for this model's k_proj/v_proj
   shapes ("Bad in-place call: input tensor size [262144, 1] and output
   tensor size [256, 2048] should match") - a library bug, not our config.
This approach sidesteps both: load the already-fp16 base model
("unsloth/tinyllama" instead of the "-bnb-4bit" version), apply the LoRA
adapter with peft directly, and merge - no quantization involved at all.
"""

@app.function(
    gpu="A100",
    volumes={"/models": model_volume},
    timeout=1200,
)
def remerge_model():
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    from peft import PeftModel

    print("🔄 Loading fp16 base model...")
    base_model = AutoModelForCausalLM.from_pretrained(
        "unsloth/tinyllama",
        torch_dtype=torch.float16,
    )
    tokenizer = AutoTokenizer.from_pretrained("/models/tinyllama-router/final")

    print("🔄 Applying LoRA adapter...")
    model = PeftModel.from_pretrained(base_model, "/models/tinyllama-router/final")

    print("🔀 Merging...")
    merged_model = model.merge_and_unload()

    print("💾 Saving merged model...")
    merged_model.save_pretrained("/models/tinyllama-router/merged")
    tokenizer.save_pretrained("/models/tinyllama-router/merged")

    print("✅ Remerged model saved to: /models/tinyllama-router/merged")
    return {"status": "success"}

# ============================================================================
# Step 5: The Entry Point
# ============================================================================
"""
This is the entry point for the Modal command.
It's what runs when you do `modal run training/modal_train.py`
"""

@app.local_entrypoint()
def main():
    """
    Main entry point for the training script.
    """
    print("🚀 Starting RouteJudge Training")
    print("=" * 50)
    print(f"\n📊 Using data from persistent storage:")
    print(f"   /data/train.jsonl")
    print(f"   /data/valid.jsonl")
    
    # Run the training
    result = train_model.remote()
    
    print(f"\n✅ Training complete! Model saved to: {result['model_path']}")
    
    # Instructions for downloading the model
    print("\n📥 To download the model to your MacBook:")
    print("   modal volume get routejudge-models /tinyllama-router/final ./tinyllama-router")
    
    print("\n🔧 To import to Ollama:")
    print("   ollama create tinyllama-router -f Modelfile")
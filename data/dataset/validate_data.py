"""
RouteJudge data validation and splitting.

Run from data/dataset/:
    python validate_data.py

Related files in this folder
----------------------------
train_data.jsonl  Input — full labeled dataset from ../generate_data.py.
                  First line may be {"_doc": "..."} (skipped by loaders).
                  Data lines: {"query", "category", "label"}.

train.jsonl       Output — ~90% of train_data.jsonl (Modal training input).

valid.jsonl       Output — ~10% held out for eval during training.

stats.json / summary.json  Optional inspection-only count files (not used here).

Upstream
--------
../seed_prompts.py   Hand-written seed queries grouped by category.
../generate_data.py  Expands seeds into variations and labels them via GPT-4o-mini.
"""
import json
import random
from collections import Counter
from pathlib import Path

def load_data(filepath):
    """Load JSONL examples, skipping blanks, ///# comments, and {_doc} headers."""
    data = []
    with open(filepath, 'r') as f:
        for line_num, line in enumerate(f, 1):
            stripped = line.strip()
            if not stripped or stripped.startswith(('//', '#')):
                continue
            try:
                item = json.loads(stripped)
            except json.JSONDecodeError as e:
                raise ValueError(
                    f"Invalid JSON on line {line_num} of {filepath}: {stripped[:80]!r}"
                ) from e
            # Skip file-level explanation rows (not training examples)
            if "_doc" in item or "query" not in item:
                continue
            data.append(item)
    return data

def validate_data(data):
    """Check data quality"""
    print("\n🔍 Validating Data Quality")
    print("=" * 50)
    
    # Check for empty queries
    empty_queries = [item for item in data if not item['query'].strip()]
    if empty_queries:
        print(f"⚠️ WARNING: {len(empty_queries)} empty queries found")
    else:
        print("✅ No empty queries found")
    
    # Check for valid labels
    valid_labels = ['EASY', 'MEDIUM', 'HARD']
    invalid_labels = [item for item in data if item['label'] not in valid_labels]
    if invalid_labels:
        print(f"⚠️ WARNING: {len(invalid_labels)} invalid labels found")
        print(f"   Invalid labels: {set(item['label'] for item in invalid_labels)}")
    else:
        print("✅ All labels are valid")
    
    # Check label distribution
    label_counts = Counter(item['label'] for item in data)
    print("\n📊 Label Distribution:")
    for label in ['EASY', 'MEDIUM', 'HARD']:
        count = label_counts.get(label, 0)
        percentage = (count / len(data)) * 100
        print(f"   {label}: {count} ({percentage:.1f}%)")
    
    # Check category distribution
    category_counts = Counter(item['category'] for item in data)
    print("\n📂 Category Distribution:")
    for category, count in category_counts.items():
        percentage = (count / len(data)) * 100
        print(f"   {category}: {count} ({percentage:.1f}%)")
    
    return label_counts, category_counts

def split_data(data, train_ratio=0.9, seed=42):
    """Split data into train and validation sets"""
    # Shuffle with fixed seed for reproducibility
    random.seed(seed)
    shuffled = data.copy()
    random.shuffle(shuffled)
    
    # Split
    split_point = int(len(shuffled) * train_ratio)
    train = shuffled[:split_point]
    valid = shuffled[split_point:]
    
    return train, valid

FILE_DOCS = {
    "train.jsonl": (
        "TRAINING split (~90% of train_data.jsonl), shuffled with a fixed seed. "
        "Uploaded to Modal volume routejudge-data as /train.jsonl and used by "
        "training/modal_train.py. Do not confuse with train_data.jsonl (the full unsplit source)."
    ),
    "valid.jsonl": (
        "VALIDATION / held-out split (~10% of train_data.jsonl). "
        "Same schema as train.jsonl; rows do NOT overlap with train.jsonl. "
        "Uploaded to Modal as /valid.jsonl for eval during training (accuracy / best checkpoint)."
    ),
}

def save_data(data, filepath, doc=None):
    """Save examples to JSONL, with an optional {_doc} header line."""
    path = Path(filepath)
    if doc is None:
        doc = FILE_DOCS.get(path.name)
    with open(path, 'w') as f:
        if doc:
            f.write(json.dumps({"_doc": doc}) + '\n')
        for item in data:
            f.write(json.dumps(item) + '\n')
    print(f"✅ Saved {len(data)} examples to: {filepath}")

def main():
    print("🚀 RouteJudge Data Validation & Splitting")
    print("=" * 50)
    
    # train_data.jsonl — full labeled set from generate_data.py (see module docstring)
    data_path = 'train_data.jsonl'
    
    if not Path(data_path).exists():
        print(f"❌ Could not find {data_path}")
        print(f"   Current directory: {Path.cwd()}")
        print(f"   Files here: {list(Path.cwd().iterdir())}")
        return
    
    print(f"\n📂 Loading data from: {data_path}")
    data = load_data(data_path)
    print(f"✅ Loaded {len(data)} examples")
    
    # Step 2: Validate
    validate_data(data)
    
    # Step 3: Split
    print("\n✂️ Splitting data into train/validation...")
    train, valid = split_data(data, train_ratio=0.9)
    print(f"   Train: {len(train)} examples (90%)")
    print(f"   Validation: {len(valid)} examples (10%)")
    
    # Step 4: Write train.jsonl (~90%) and valid.jsonl (~10%) in this folder
    print("\n💾 Saving split files...")
    save_data(train, 'train.jsonl')
    save_data(valid, 'valid.jsonl')
    
    print("\n✅ Validation complete!")
    print("   - train.jsonl (for training)")
    print("   - valid.jsonl (for validation)")

if __name__ == "__main__":
    main()
"""
Generate the RouteJudge training dataset from seed prompts.

Run from data/:
    python generate_data.py

Requires OPENAI_API_KEY in .env (project root).

Files
-----
Reads  seed_prompts.py  — SEED_PROMPTS dict of category -> list of seed queries.
Writes train_data.jsonl — labeled dataset in dataset/ (or cwd if path is adjusted).
                          Each line: {"query": str, "category": str, "label": "EASY"|"MEDIUM"|"HARD"}.

Next step: run dataset/validate_data.py to quality-check and split into
train.jsonl and valid.jsonl.
"""
import openai
import json
import time
from pathlib import Path
from dotenv import load_dotenv
import os
from seed_prompts import SEED_PROMPTS  # Import from our new file

# Load environment variables
load_dotenv()
client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# ---- EXPAND TO 3,000 VARIATIONS ----

def expand_prompts(seed_prompts, target=3000):
    
    expanded = []
    
    for category, prompts in seed_prompts.items():
        for seed in prompts:
            # Variation 1: Original
            expanded.append({"query": seed, "category": category})
            
            # Variation 2: Rephrase
            expanded.append({"query": f"Can you tell me {seed.lower()}?", "category": category})
            
            # Variation 3: Add "please"
            expanded.append({"query": f"Please {seed}", "category": category})
            
            # Variation 4: Add "I need to know"
            expanded.append({"query": f"I need to know: {seed}", "category": category})
            
            # Variation 5: Add "What is" or "Tell me about"
            if seed.startswith(("What", "How", "Why", "When", "Where", "Who")):
                expanded.append({"query": f"Explain {seed.lower()}", "category": category})
            else:
                expanded.append({"query": f"Tell me about {seed.lower()}", "category": category})
            
            # Variation 6: Add "Help me"
            expanded.append({"query": f"Help me {seed.lower()}", "category": category})
    
    # If we have too many, trim to target
    return expanded[:target]

# ---- LABEL EACH QUERY ----

def label_query(query):
    """Use GPT-4o-mini to classify the query."""
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": """Classify this user query as EXACTLY one of:
                    
                    EASY: Simple facts, basic math, grammar, yes/no questions.
                    MEDIUM: Summarization, basic coding, simple reasoning, advice.
                    HARD: Creative writing, multi-step reasoning, emotional nuance.
                    
                    Output ONLY the single word: EASY, MEDIUM, or HARD."""
                },
                {"role": "user", "content": query}
            ],
            temperature=0.0,
            max_tokens=5
        )
        
        label = response.choices[0].message.content.strip().upper()
        
        # Validate
        if label not in ["EASY", "MEDIUM", "HARD"]:
            label = "MEDIUM"
        
        return label
    except Exception as e:
        print(f"Error labeling: {query[:50]}... {e}")
        return "MEDIUM"

# ---- MAIN GENERATION FUNCTION ----

def generate_dataset(target=3000):
    print("🚀 Generating RouteJudge Training Dataset")
    print("=" * 50)
    
    # Step 1: Expand prompts
    print(f"\n📝 Expanding seed prompts to {target} variations...")
    all_queries = expand_prompts(SEED_PROMPTS, target)
    print(f"✅ Generated {len(all_queries)} queries")
    
    # Step 2: Label each query
    print("\n🏷️ Labeling queries with GPT-4o-mini...")
    print(f"   (This will take ~10 minutes and cost ~$0.05)")
    print("-" * 50)
    
    labeled_data = []
    
    for i, item in enumerate(all_queries):
        query = item["query"]
        category = item["category"]
        
        # Label the query
        label = label_query(query)
        
        labeled_data.append({
            "query": query,
            "category": category,
            "label": label
        })
        
        # Progress update
        if (i + 1) % 100 == 0:
            print(f"   Labeled {i + 1}/{len(all_queries)} queries...")
        
        # Rate limiting
        time.sleep(0.05)
    
    print(f"\n✅ Labeled {len(labeled_data)} queries")
    
    # Step 3: Save to file
    output_path = Path("train_data.jsonl")
    
    with open(output_path, "w") as f:
        for item in labeled_data:
            f.write(json.dumps(item) + "\n")
    
    print(f"\n💾 Saved to: {output_path}")
    
    # Step 4: Show statistics
    show_statistics(labeled_data)
    
    return labeled_data

# ---- SHOW STATISTICS ----

def show_statistics(data):
    from collections import Counter
    
    label_counts = Counter(item["label"] for item in data)
    category_counts = Counter(item["category"] for item in data)
    
    print("\n📊 Dataset Statistics")
    print("=" * 50)
    
    print("\n🏷️ Label Distribution:")
    for label, count in label_counts.items():
        percentage = (count / len(data)) * 100
        print(f"   {label}: {count} ({percentage:.1f}%)")
    
    print("\n📂 Category Distribution:")
    for category, count in category_counts.items():
        percentage = (count / len(data)) * 100
        print(f"   {category}: {count} ({percentage:.1f}%)")

# ---- RUN IT ----

if __name__ == "__main__":
    generate_dataset(target=3000)
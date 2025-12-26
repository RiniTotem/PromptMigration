#!/usr/bin/env python3
"""
Baseline Comparison: Same Prompt on Multiple Models with BERTScore

Tests the SAME prompt on both GPT-OSS and Gemma3 to see if prompt 
simplification is actually necessary.
"""

import json
import os
import sys
from pathlib import Path

# Add parent directory to path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models.ollama_client import OllamaClient
from src.engine.migration_engine import EvalExample

# Try to import BERTScore, install if needed
try:
    from bert_score import score as bert_score
    BERTSCORE_AVAILABLE = True
except ImportError:
    print("⚠️  BERTScore not installed. Installing now...")
    os.system("pip install bert-score")
    try:
        from bert_score import score as bert_score
        BERTSCORE_AVAILABLE = True
    except ImportError:
        print("❌ Failed to install BERTScore. Will use basic metrics only.")
        BERTSCORE_AVAILABLE = False


def load_text(path: Path) -> str:
    """Load text from file."""
    return path.read_text(encoding="utf-8")


def load_examples(path: Path):
    """Load evaluation examples from JSONL file."""
    examples = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                row = json.loads(line)
                if "file_path" in row:
                    blog_file = ROOT / row["file_path"]
                    input_text = blog_file.read_text(encoding="utf-8")
                else:
                    input_text = row["input_text"]
                
                examples.append(EvalExample(
                    id=row["id"],
                    input_text=input_text,
                    ground_truth=row.get("ground_truth"),
                ))
    return examples


def calculate_bertscore(predictions, references):
    """Calculate BERTScore F1 between predictions and references."""
    if not BERTSCORE_AVAILABLE:
        return None
    
    P, R, F1 = bert_score(predictions, references, lang="en", verbose=False)
    return {
        "precision": float(P.mean()),
        "recall": float(R.mean()),
        "f1": float(F1.mean())
    }


def evaluate_prompt_quality(output: str) -> dict:
    """Simple rubric scoring."""
    scores = {
        "has_json": 1.0 if '{' in output and '}' in output else 0.0,
        "has_author": 1.0 if 'author' in output.lower() else 0.0,
        "has_word_count": 1.0 if 'word_count' in output.lower() else 0.0,
        "has_pce": 1.0 if 'pce' in output.lower() else 0.0,
    }
    scores["total"] = sum(scores.values()) / 4.0
    return scores


def main():
    print("="*70)
    print("BASELINE COMPARISON: Same Prompt, Multiple Models")
    print("="*70)
    
    # Load the original source prompt
    prompt_path = ROOT / "data" / "prompts" / "source_gemini.txt"
    prompt = load_text(prompt_path)
    
    print(f"\n📝 Using prompt: {prompt_path.name}")
    print(f"   Length: {len(prompt)} chars")
    
    # Initialize models
    print("\n🔧 Initializing models...")
    gpt_oss = OllamaClient(model_name="gpt-oss")
    gemma3 = OllamaClient(model_name="gemma3:1b")
    
    print(f"   ✓ GPT-OSS (20B)")
    print(f"   ✓ Gemma3:1b (1B)")
    
    # Load examples (use all 10)
    examples = load_examples(ROOT / "data" / "eval_examples.jsonl")
    print(f"\n📊 Testing on {len(examples)} blog posts")
    
    # Run comparison
    results = []
    gpt_outputs = []
    gemma_outputs = []
    
    for i, example in enumerate(examples, 1):
        print(f"\n[{i}/{len(examples)}] Processing: {example.id}")
        
        filled_prompt = prompt.format(input=example.input_text[:1000])
        
        # Test GPT-OSS
        print(f"   ├─ GPT-OSS...", end="", flush=True)
        gpt_resp = gpt_oss.generate(filled_prompt)
        gpt_output = gpt_resp['output']
        gpt_score = evaluate_prompt_quality(gpt_output)
        print(f" Score: {gpt_score['total']:.2f}")
        
        # Test Gemma3
        print(f"   └─ Gemma3...", end="", flush=True)
        gemma_resp = gemma3.generate(filled_prompt)
        gemma_output = gemma_resp['output']
        gemma_score = evaluate_prompt_quality(gemma_output)
        print(f" Score: {gemma_score['total']:.2f}")
        
        gpt_outputs.append(gpt_output)
        gemma_outputs.append(gemma_output)
        
        results.append({
            "example_id": example.id,
            "gpt_oss_output": gpt_output,
            "gpt_oss_score": gpt_score,
            "gemma3_output": gemma_output,
            "gemma3_score": gemma_score
        })
    
    # Calculate BERTScore
    print(f"\n{'='*70}")
    print("CALCULATING BERTSCORE...")
    print(f"{'='*70}")
    
    if BERTSCORE_AVAILABLE:
        bert_results = calculate_bertscore(gemma_outputs, gpt_outputs)
        print(f"\n✓ BERTScore (Gemma3 vs GPT-OSS):")
        print(f"   Precision: {bert_results['precision']:.3f}")
        print(f"   Recall:    {bert_results['recall']:.3f}")
        print(f"   F1:        {bert_results['f1']:.3f}")
    else:
        bert_results = None
        print("\n⚠️  BERTScore not available")
    
    # Aggregate scores
    avg_gpt_score = sum(r['gpt_oss_score']['total'] for r in results) / len(results)
    avg_gemma_score = sum(r['gemma3_score']['total'] for r in results) / len(results)
    
    summary = {
        "prompt_used": prompt_path.name,
        "num_examples": len(examples),
        "gpt_oss_avg_score": avg_gpt_score,
        "gemma3_avg_score": avg_gemma_score,
        "score_difference": avg_gpt_score - avg_gemma_score,
        "bertscore": bert_results
    }
    
    # Save results
    output_dir = ROOT / "outputs"
    output_dir.mkdir(exist_ok=True)
    
    results_path = output_dir / "baseline_comparison_results.json"
    with open(results_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    summary_path = output_dir / "baseline_comparison_summary.json"
    with open(summary_path, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
    
    # Print summary
    print(f"\n{'='*70}")
    print("SUMMARY")
    print(f"{'='*70}")
    print(f"\nPrompt: {prompt_path.name}")
    print(f"Examples: {len(examples)}")
    print(f"\n{'Model':<20} {'Avg Score':<15} {'Winner'}")
    print(f"{'-'*70}")
    print(f"{'GPT-OSS (20B)':<20} {avg_gpt_score:<15.3f} {'🏆' if avg_gpt_score > avg_gemma_score else ''}")
    print(f"{'Gemma3:1b (1B)':<20} {avg_gemma_score:<15.3f} {'🏆' if avg_gemma_score > avg_gpt_score else ''}")
    print(f"\nScore Difference: {abs(avg_gpt_score - avg_gemma_score):.3f}")
    
    if bert_results:
        print(f"\nBERTScore F1 (semantic similarity): {bert_results['f1']:.3f}")
        if bert_results['f1'] > 0.85:
            print("   → Outputs are VERY similar")
        elif bert_results['f1'] > 0.70:
            print("   → Outputs are moderately similar")
        else:
            print("   → Outputs are quite different")
    
    print(f"\n{'='*70}")
    print(f"✓ Results saved:")
    print(f"   {results_path}")
    print(f"   {summary_path}")
    print(f"{'='*70}")
    
    # Conclusion
    print(f"\n📋 KEY FINDING:")
    if abs(avg_gpt_score - avg_gemma_score) < 0.1:
        print("   Both models perform SIMILARLY with the same prompt!")
        print("   → Prompt simplification may NOT be necessary")
    elif avg_gemma_score < avg_gpt_score - 0.2:
        print("   Gemma3 performs WORSE with this prompt")
        print("   → Prompt simplification likely helps")
    else:
        print("   Results are mixed - further testing recommended")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
CLI script to run prompt migration evaluation.
Compares source model (Gemini) against target model (local Ollama).
"""

import json
import os
import sys
from pathlib import Path

# Add parent directory to path to enable imports
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models.gemini_client import GeminiClient
from src.models.ollama_client import OllamaClient
from src.engine.migration_engine import (
    PromptMigrationEngine,
    EvalExample,
)
from src.engine.evaluation import RUBRIC

# Root directory
ROOT = Path(__file__).resolve().parents[1]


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
                # Load blog content from file if file_path is provided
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


def aggregate_results(results):
    """Calculate aggregate metrics from results."""
    if not results:
        return {}
    
    avg_source_latency = sum(r.source_latency_ms for r in results) / len(results)
    avg_target_latency = sum(r.target_latency_ms for r in results) / len(results)
    avg_similarity = sum(r.text_similarity for r in results) / len(results)
    avg_source_score = sum(r.source_score for r in results) / len(results)
    avg_target_score = sum(r.target_score for r in results) / len(results)
    
    return {
        "total_examples": len(results),
        "avg_source_latency_ms": round(avg_source_latency, 2),
        "avg_target_latency_ms": round(avg_target_latency, 2),
        "latency_speedup": round(avg_source_latency / avg_target_latency, 2) if avg_target_latency > 0 else 0,
        "avg_text_similarity": round(avg_similarity, 3),
        "avg_source_score": round(avg_source_score, 3),
        "avg_target_score": round(avg_target_score, 3),
        "score_retention": round(avg_target_score / avg_source_score, 3) if avg_source_score > 0 else 0,
    }


def main():
    """Main execution function."""
    print("=" * 60)
    print("Prompt Migration Evaluation")
    print("=" * 60)
    
    # Load prompts
    print("\nLoading prompt templates...")
    source_prompt = load_text(ROOT / "data" / "prompts" / "source_gemini.txt")
    target_prompt = load_text(ROOT / "data" / "prompts" / "target_ollama.txt")
    
    # Configure models
    print("Configuring models...")
    #gemini_api_key = os.getenv("GEMINI_API_KEY", "AIzaSyCxqN-zVJmYS-YqSCvuMQP7dvX2ghKJ1do")
    gemini_api_key = "AIzaSyCxqN-zVJmYS-YqSCvuMQP7dvX2ghKJ1do"
    print("  ├─ Testing Gemini API connection...", end="", flush=True)
    try:
        gemini = GeminiClient(api_key=gemini_api_key, model_name="gemini-2.5-flash")
        print(" ✓")
    except Exception as e:
        print(f" ✗")
        print(f"  └─ Error: {str(e)}")
        print("\n⚠️  Gemini API connection failed. Please check your API key.")
        return
    
    # You can change the Ollama model here to test different small models
    # Examples: "llama3.2:latest", "gemma3:1b", "qwen2:0.5b", "phi3:mini"
    ollama_model = os.getenv("OLLAMA_MODEL", "gemma3:1b")
    
    print(f"  ├─ Testing Ollama connection...", end="", flush=True)
    try:
        small_model = OllamaClient(model_name=ollama_model)
        # Quick test to verify Ollama is running
        import requests
        test_resp = requests.get("http://localhost:11434/api/tags", timeout=2)
        test_resp.raise_for_status()
        print(" ✓")
    except requests.exceptions.ConnectionError:
        print(f" ✗")
        print(f"  └─ Error: Cannot connect to Ollama at http://localhost:11434")
        print("\n⚠️  Ollama is not running. Please start Ollama first.")
        print("     Run: ollama serve")
        print(f"     Then: ollama pull {ollama_model}")
        return
    except Exception as e:
        print(f" ✗")
        print(f"  └─ Error: {str(e)}")
        return
    
    print(f"  ├─ Source: {gemini.name}")
    print(f"  └─ Target: {small_model.name}")
    
    # Create engine
    engine = PromptMigrationEngine(
        source_client=gemini,
        target_client=small_model,
        source_prompt_template=source_prompt,
        target_prompt_template=target_prompt,
        rubric=RUBRIC,
    )
    
    # Load examples
    print("\nLoading evaluation examples...")
    examples = load_examples(ROOT / "data" / "eval_examples.jsonl")
    print(f"  Loaded {len(examples)} examples")
    
    # Run evaluation
    print(f"\nRunning evaluation...")
    print(f"{'='*60}")
    results = []
    for i, ex in enumerate(examples, 1):
        print(f"\n[{i}/{len(examples)}] Processing: {ex.id}")
        try:
            print(f"  ├─ Generating with {gemini.name}...", end="", flush=True)
            result = engine.run_example(ex)
            print(f" ✓ ({result.source_latency_ms:.0f}ms)")
            print(f"  ├─ Generating with {small_model.name}...", end="", flush=True)
            print(f" ✓ ({result.target_latency_ms:.0f}ms)")
            print(f"  ├─ Similarity: {result.text_similarity:.3f}")
            print(f"  ├─ Source score: {result.source_score:.3f}")
            print(f"  └─ Target score: {result.target_score:.3f}")
            results.append(result)
        except Exception as e:
            error_msg = str(e)
            print(f" ✗ FAILED")
            
            # Check for quota errors
            if "429" in error_msg or "RESOURCE_EXHAUSTED" in error_msg or "quota" in error_msg.lower():
                print(f"  └─ Error: API quota exceeded")
                print(f"\n{'='*60}")
                print("⚠️  QUOTA EXCEEDED - Gemini API rate limit reached")
                print("="*60)
                print(f"Processed: {len(results)}/{len(examples)} examples")
                print(f"\nOptions:")
                print(f"  1. Wait ~1 minute and try again")
                print(f"  2. Use a different API key")
                print(f"  3. Continue with Ollama-only evaluation")
                print("="*60)
                break
            else:
                print(f"  └─ Error: {error_msg}")
                import traceback
                traceback.print_exc()
            continue
    
    # Save results
    out_path = ROOT / "outputs"
    out_path.mkdir(exist_ok=True)
    
    if not results:
        print("\n" + "="*60)
        print("\u26a0️  ERROR: No results generated. All examples failed.")
        print("="*60)
        return
    
    output_file = out_path / f"gemini_vs_{ollama_model.replace(':', '-')}.jsonl"
    engine.save_jsonl(results, str(output_file))
    print(f"\n✓ Results saved to: {output_file}")
    
    # Calculate and display aggregates
    print("\n" + "=" * 60)
    print("Aggregate Metrics")
    print("=" * 60)
    agg = aggregate_results(results)
    for key, value in agg.items():
        print(f"  {key:30s}: {value}")
    
    # Save aggregates
    agg_file = out_path / f"gemini_vs_{ollama_model.replace(':', '-')}_summary.json"
    with open(agg_file, "w", encoding="utf-8") as f:
        json.dump(agg, f, indent=2, ensure_ascii=False)
    print(f"\n✓ Summary saved to: {agg_file}")
    
    print("\n" + "=" * 60)
    print("Evaluation complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()

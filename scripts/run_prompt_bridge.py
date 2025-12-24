#!/usr/bin/env python3
"""
Run PromptBridge: Cross-Model Prompt Transfer

This script implements the PromptBridge methodology from the paper:
1. Calibration: Find optimal prompts for source & target models
2. Mapping: Learn transformation patterns
3. Transfer: Apply to unseen tasks

Usage:
    python scripts/run_prompt_bridge.py --calibrate
    python scripts/run_prompt_bridge.py --transfer
"""

import json
import os
import sys
from pathlib import Path

# Add parent directory to path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.models.gemini_client import GeminiClient
from src.models.ollama_client import OllamaClient
from src.engine.prompt_bridge import PromptBridge, MAP_RPE
from src.engine.migration_engine import EvalExample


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


def simple_evaluation_fn(model, prompt_template, examples):
    """
    Simple evaluation function for prompt quality.
    
    Returns score based on:
    - JSON format presence
    - Key fields present
    - Reasonable response length
    """
    scores = []
    for ex in examples:
        try:
            filled_prompt = prompt_template.format(input=ex.input_text[:1000])
            response = model.generate(filled_prompt)
            output = response['output']
            
            # Score components
            has_json = 1.0 if '{' in output and '}' in output else 0.0
            has_author = 1.0 if 'author' in output.lower() else 0.0
            has_word_count = 1.0 if 'word_count' in output.lower() else 0.0
            has_pce = 1.0 if 'pce' in output.lower() else 0.0
            
            score = (has_json + has_author + has_word_count + has_pce) / 4.0
            scores.append(score)
        except KeyError as e:
            # This happens when prompt_template has unmatched braces or format keys
            print(f"    Error evaluating (KeyError): {str(e)}")
            print(f"    Prompt template snippet: {prompt_template[:200]}...")
            scores.append(0.0)
        except Exception as e:
            print(f"    Error evaluating ({type(e).__name__}): {str(e)}")
            import traceback
            print(f"    Traceback: {traceback.format_exc()[:300]}")
            scores.append(0.0)
    
    return sum(scores) / len(scores) if scores else 0.0


def run_calibration():
    """Phase 1: Calibration on alignment tasks."""
    print("="*70)
    print("PROMPTBRIDGE: CALIBRATION PHASE")
    print("="*70)
    
    # Configure models - Using Ollama gpt-oss instead of Gemini
    source_model = OllamaClient(model_name="gpt-oss")
    target_model = OllamaClient(model_name="gemma3:1b")
    mapping_model = OllamaClient(model_name="gpt-oss")  # For reflection/mapping tasks
    
    # Initialize PromptBridge
    bridge = PromptBridge(
        source_model=source_model,
        target_model=target_model,
        mapping_extractor=mapping_model,
        adapter_model=mapping_model
    )
    
    # Load alignment tasks (use subset of blogs)
    all_examples = load_examples(ROOT / "data" / "eval_examples.jsonl")
    
    # Create alignment tasks (first 1 blog only for faster testing)
    alignment_tasks = [
        {
            'name': f'Blog Alignment {i+1}',
            'examples': [all_examples[i]]
        }
        for i in range(min(1, len(all_examples)))  # Changed from 3 to 1
    ]
    
    # Initial prompt template
    initial_prompt = load_text(ROOT / "data" / "prompts" / "source_gemini.txt")
    
    # Run calibration
    print(f"\nAlignment Tasks: {len(alignment_tasks)}")
    print(f"Source Model: {source_model.name}")
    print(f"Target Model: {target_model.name}")
    print(f"\nStarting calibration...\n")
    
    mapping = bridge.calibrate(
        alignment_tasks=alignment_tasks,
        initial_prompt=initial_prompt,
        evaluation_fn=simple_evaluation_fn
    )
    
    # Save mapping
    output_path = ROOT / "outputs" / "prompt_bridge_mapping.json"
    output_path.parent.mkdir(exist_ok=True)
    bridge.save_mapping(str(output_path))
    
    print(f"\n{'='*70}")
    print(f"✓ Calibration complete!")
    print(f"  Mapping saved to: {output_path}")
    print(f"{'='*70}")
    
    print(f"\n📋 LEARNED TRANSFORMATION PATTERN:")
    print(f"{'-'*70}")
    print(mapping.pattern_description[:500] + "...")
    print(f"{'-'*70}")


def run_transfer():
    """Phase 2: Transfer to unseen tasks."""
    print("="*70)
    print("PROMPTBRIDGE: TRANSFER PHASE")
    print("="*70)
    
    # Load saved mapping
    mapping_path = ROOT / "outputs" / "prompt_bridge_mapping.json"
    if not mapping_path.exists():
        print(f"\n❌ No mapping found at {mapping_path}")
        print("   Run calibration first: python scripts/run_prompt_bridge.py --calibrate")
        return
    
    # Configure models - Using Ollama gpt-oss instead of Gemini
    source_model = OllamaClient(model_name="gpt-oss")
    target_model = OllamaClient(model_name="gemma3:1b")
    adapter_model = OllamaClient(model_name="gpt-oss")
    
    # Initialize and load mapping
    bridge = PromptBridge(
        source_model=source_model,
        target_model=target_model,
        mapping_extractor=adapter_model,
        adapter_model=adapter_model
    )
    bridge.load_mapping(str(mapping_path))
    
    print(f"\n✓ Loaded mapping: {mapping_path}")
    print(f"  {source_model.name} → {target_model.name}")
    
    # Load unseen task (blogs 4-10)
    all_examples = load_examples(ROOT / "data" / "eval_examples.jsonl")
    unseen_examples = all_examples[3:7]  # Use blogs 4-7 as unseen
    
    # Original source prompt
    source_prompt = load_text(ROOT / "data" / "prompts" / "source_gemini.txt")
    
    print(f"\n{'='*70}")
    print("ADAPTING PROMPT TO TARGET MODEL")
    print(f"{'='*70}")
    
    # Adapt prompt using PromptBridge
    adapted_prompt = bridge.adapt_prompt(source_prompt)
    
    print(f"\n📝 ORIGINAL PROMPT (Source):")
    print(f"{'-'*70}")
    print(source_prompt[:300] + "...")
    print(f"{'-'*70}")
    
    print(f"\n🔄 ADAPTED PROMPT (Target):")
    print(f"{'-'*70}")
    print(adapted_prompt[:300] + "...")
    print(f"{'-'*70}")
    
    # Save adapted prompt
    adapted_path = ROOT / "data" / "prompts" / "target_adapted_promptbridge.txt"
    adapted_path.write_text(adapted_prompt, encoding="utf-8")
    print(f"\n✓ Saved adapted prompt to: {adapted_path}")
    
    # Test on unseen examples
    print(f"\n{'='*70}")
    print(f"TESTING ON UNSEEN TASKS ({len(unseen_examples)} blogs)")
    print(f"{'='*70}")
    
    results = []
    for i, example in enumerate(unseen_examples, 1):
        print(f"\n[{i}/{len(unseen_examples)}] Testing: {example.id}")
        
        # Test with source model + original prompt
        print(f"  ├─ Source model + original prompt...", end="", flush=True)
        source_resp = source_model.generate(source_prompt.format(input=example.input_text))
        print(f" ✓")
        
        # Test with target model + adapted prompt
        print(f"  └─ Target model + adapted prompt...", end="", flush=True)
        target_resp = target_model.generate(adapted_prompt.format(input=example.input_text))
        print(f" ✓")
        
        results.append({
            'example_id': example.id,
            'source_output': source_resp['output'],
            'target_output': target_resp['output']
        })
    
    # Save results
    results_path = ROOT / "outputs" / "promptbridge_transfer_results.json"
    with open(results_path, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"\n{'='*70}")
    print(f"✓ Transfer complete!")
    print(f"  Results saved to: {results_path}")
    print(f"{'='*70}")


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Run PromptBridge framework')
    parser.add_argument(
        '--mode',
        choices=['calibrate', 'transfer', 'both'],
        default='both',
        help='Run calibration, transfer, or both phases'
    )
    
    args = parser.parse_args()
    
    if args.mode in ['calibrate', 'both']:
        run_calibration()
    
    if args.mode in ['transfer', 'both']:
        if args.mode == 'both':
            print("\n" + "="*70 + "\n")
        run_transfer()


if __name__ == "__main__":
    main()

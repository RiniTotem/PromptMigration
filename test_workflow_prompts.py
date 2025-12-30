"""
Test Suite for Prompt Migration System
Tests both objective (solvable) and workflow-based (context-dependent) prompts
"""
import main
import json
import os
import time
from prompt_knowledge_base import save_knowledge_base

def run_tests():
    # 1. Objective Prompts (Math/Logic - Verifies Qwen's correctness checking)
    objective_prompts = [
        "A farmer has 17 sheep. All but 9 die. How many sheep are left?",
        "If I have a 3 gallon jug and a 5 gallon jug, how can I measure exactly 4 gallons of water?"
    ]

    # 2. Workflow Prompts (Context-dependent - Verifies task completion quality)
    workflow_prompts = [
        "Draft a professional email to a client explaining that their project delivery will be delayed by 2 days due to a technical server migration issue. Offer a 5% discount on the next invoice as a gesture of goodwill.",
        "Summarize the key differences between REST and GraphQL APIs for a junior developer, focusing on when to use which."
    ]

    results = []

    print("Starting Prompt Migration Test Suite\n")

    # Test Objective Prompts
    print("--- Testing Objective Prompts (Correctness) ---")
    for prompt in objective_prompts:
        print(f"\nTesting prompt: {prompt[:50]}...")
        try:
            result = main.migrate_prompt_with_base(
                prompt=prompt,
                shifted_model_name="Groq_LLaMA_3.1_8B",
                shifted_model_fn=main.groq_llama_31_8b_instant,
                iterations=3  # Limit iterations for testing speed
            )
            results.append({
                "type": "Objective",
                "prompt": prompt,
                "success": result["achieved_quality"] >= result["base_quality"],
                "base_quality": result["base_quality"],
                "achieved_quality": result["achieved_quality"],
                "final_prompt": result["final_prompt"]
            })
        except Exception as e:
            print(f"[ERROR] Error testing prompt: {e}")
            results.append({"type": "Objective", "prompt": prompt, "error": str(e)})

    # Test Workflow Prompts
    print("\n--- Testing Workflow Prompts (Quality) ---")
    for prompt in workflow_prompts:
        print(f"\nTesting prompt: {prompt[:50]}...")
        try:
            result = main.migrate_prompt_with_base(
                prompt=prompt,
                shifted_model_name="Groq_LLaMA_3.1_8B",
                shifted_model_fn=main.groq_llama_31_8b_instant,
                iterations=3
            )
            results.append({
                "type": "Workflow",
                "prompt": prompt,
                "success": result["achieved_quality"] >= result["base_quality"],
                "base_quality": result["base_quality"],
                "achieved_quality": result["achieved_quality"],
                "final_prompt": result["final_prompt"]
            })
        except Exception as e:
            print(f"[ERROR] Error testing prompt: {e}")
            results.append({"type": "Workflow", "prompt": prompt, "error": str(e)})

    # Generate Report
    generate_report(results)

def generate_report(results):
    report_file = "test_results_report.md"
    with open(report_file, "w", encoding="utf-8") as f:
        f.write("# Prompt Migration System Test Report\n\n")
        
        # Summary
        success_count = sum(1 for r in results if r.get("success", False))
        f.write(f"## Summary\n")
        f.write(f"- Total Tests: {len(results)}\n")
        f.write(f"- Success Rate: {success_count}/{len(results)} ({success_count/len(results)*100:.1f}%)\n\n")
        
        # Detailed Results
        f.write("## Detailed Results\n\n")
        for r in results:
            status = "✅ PASS" if r.get("success") else "❌ FAIL"
            if "error" in r:
                status = "⚠ ERROR"
            
            f.write(f"### {status} - {r['type']}: {r['prompt'][:30]}...\n")
            if "error" in r:
                f.write(f"- Error: {r['error']}\n")
            else:
                f.write(f"- Base Quality: {r['base_quality']}/10\n")
                f.write(f"- Achieved Quality: {r['achieved_quality']}/10\n")
                f.write(f"- Final Prompt:\n```\n{r['final_prompt']}\n```\n")
            f.write("\n---\n")
            
    print(f"\n[DONE] Test report generated: {report_file}")
    
    # 3. Show Knowledge Base Insights
    print("\n--- Knowledge Base Insights ---")
    try:
        with open("prompt_directory.json", "r") as f:
            prompt_dir = json.load(f)
        from prompt_knowledge_base import save_knowledge_base
        insights = save_knowledge_base("Groq_LLaMA_3.1_8B", prompt_dir, insight_fn=main.groq_qwen_32b)
        print(json.dumps(insights, indent=2))
    except Exception as e:
        print(f"Could not load insights: {e}")

if __name__ == "__main__":
    run_tests()

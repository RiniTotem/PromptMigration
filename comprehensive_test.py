"""
Comprehensive Test Suite v2
Tests diverse prompt categories across multiple models to verify migration & learning.
"""
import main
import json
import time
import csv
from prompt_knowledge_base import save_knowledge_base

def run_comprehensive_tests():
    # 1. Configuration
    models_to_test = [
        {"name": "Groq_LLaMA_3.1_8B", "fn": main.groq_llama_31_8b_instant},
        {"name": "Groq_Moonshot_K2", "fn": main.groq_moonshot_k2}
    ]

    # 2. Test Cases Dictionary
    test_cases = {
        "Logic & Math": [
            "A farmer has 17 sheep. All but 9 die. How many sheep are left?",
            "If I have a 3 gallon jug and a 5 gallon jug, how can I measure exactly 4 gallons of water?",
            "If Susan is taller than Mary, and Mary is shorter than Jane, who is the shortest? Explain clearly."
        ],
        "Coding & Tech": [
            "Write a Python function `validate_email(email)` using regex. Handle exceptions.",
            "Explain the difference between TCP and UDP to a 5-year-old using a pizza delivery analogy.",
            "Debug this code: `def add(a,b): return a-b`. It fails unit tests."
        ],
        "Creative & Writing": [
            "Write a haiku about a server crashing on Friday evening.",
            "Draft a polite but firm email to a coworker who keeps missing deadlines, asking for a meeting.",
            "Describe the taste of a lemon to someone who has never tasted one, using only texture metaphors."
        ],
        "Data Extraction": [
            "Extract the name, date, and location from: 'Join us at Central Park on July 4th, 2025! Contact Mike.' Return JSON.",
            "Summarize the following text into 3 bullet points: [Insert long text about photosynthesis...]" 
        ]
    }
    
    # Fill in the placeholder text for summarization
    test_cases["Data Extraction"][1] = test_cases["Data Extraction"][1].replace(
        "[Insert long text about photosynthesis...]",
        "Photosynthesis is a process used by plants and other organisms to convert light energy into chemical energy that, through cellular respiration, can later be released to fuel the organism's activities. This chemical energy is stored in carbohydrate molecules, such as sugars, which are synthesized from carbon dioxide and water – hence the name photosynthesis. In most cases, oxygen is also released as a waste product. Most plants, most algae, and cyanobacteria perform photosynthesis; such organisms are called photoautotrophs."
    )

    print("🚀 Starting Comprehensive Stress Test Suite v2\n")
    
    # Initialize CSV Log
    csv_file = "test_prompt_migration_log.csv"
    with open(csv_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Model", "Category", "Original Prompt", "Final Prompt", "Base Quality", "Achieved Quality", "Status"])

    results = []

    for model in models_to_test:
        model_name = model["name"]
        model_fn = model["fn"]
        print(f"\n==========================================")
        print(f"🤖 TESTING MODEL: {model_name}")
        print(f"==========================================\n")

        for category, prompts in test_cases.items():
            print(f"\n--- Category: {category} ---")
            for prompt in prompts:
                # Truncate prompt for display
                print(f"\nTesting: {prompt[:40]}...")
                try:
                    result = main.migrate_prompt_with_base(
                        prompt=prompt,
                        shifted_model_name=model_name,
                        shifted_model_fn=model_fn,
                        iterations=3 # Keep it fast
                    )
                    
                    success = result["achieved_quality"] >= result["base_quality"]
                    status_icon = "✅ PASS" if success else "❌ FAIL"
                    status_text = "PASS" if success else "FAIL"
                    
                    results.append({
                        "model": model_name,
                        "category": category,
                        "prompt": prompt,
                        "success": success,
                        "base_quality": result["base_quality"],
                        "achieved_quality": result["achieved_quality"],
                        "final_prompt": result["final_prompt"]
                    })
                    print(f"  Result: {status_icon} ({result['achieved_quality']}/{result['base_quality']})")
                    
                    # Log to CSV
                    with open(csv_file, "a", newline="", encoding="utf-8") as f:
                        writer = csv.writer(f)
                        writer.writerow([
                            model_name, 
                            category, 
                            prompt, 
                            result["final_prompt"], 
                            result["base_quality"], 
                            result["achieved_quality"], 
                            status_text
                        ])
                    
                except Exception as e:
                    print(f"  [ERROR] {e}")
                    results.append({"model": model_name, "category": category, "prompt": prompt, "error": str(e)})
                    
                    # Log Error to CSV
                    with open(csv_file, "a", newline="", encoding="utf-8") as f:
                        writer = csv.writer(f)
                        writer.writerow([model_name, category, prompt, "ERROR", 0, 0, f"ERROR: {str(e)}"])

    # Generate Comparative Report
    generate_report_v2(results)
    
    # Save Insights
    print("\n💾 Updating Knowledge Base with new insights...")
    try:
        with open("prompt_directory.json", "r") as f:
            prompt_dir = json.load(f)
        
        # Save for both models
        for model in models_to_test:
            save_knowledge_base(model["name"], prompt_dir, insight_fn=main.groq_qwen_32b)
    except Exception as e:
        print(f"Warning: Could not update knowledge base: {e}")

def generate_report_v2(results):
    report_file = "comprehensive_test_report.md"
    try:
        with open(report_file, "w", encoding="utf-8") as f:
            f.write("# Comprehensive Model Stress Test Report\n\n")
            
            # Summary Table
            f.write("## Summary Statistics\n\n")
            f.write("| Model | Category | Pass Rate | Avg Qual |\n")
            f.write("|-------|----------|-----------|----------|\n")
            
            # Group by Model -> Category
            stats = {}
            for r in results:
                if "error" in r: continue
                model = r["model"]
                cat = r["category"]
                if model not in stats: stats[model] = {}
                if cat not in stats[model]: stats[model][cat] = {"pass": 0, "total": 0, "qual_sum": 0}
                
                stats[model][cat]["total"] += 1
                if r["success"]: stats[model][cat]["pass"] += 1
                stats[model][cat]["qual_sum"] += r["achieved_quality"]
                
            for model in stats:
                for cat in stats[model]:
                    s = stats[model][cat]
                    pass_rate = (s["pass"] / s["total"]) * 100
                    avg_qual = s["qual_sum"] / s["total"]
                    f.write(f"| {model} | {cat} | {pass_rate:.0f}% ({s['pass']}/{s['total']}) | {avg_qual:.1f} |\n")
            
            f.write("\n## Detailed Failures (Needs Attention)\n\n")
            for r in results:
                if "error" in r:
                    f.write(f"- **{r['model']}**: {r['prompt'][:30]}... ERROR: {r['error']}\n")
                elif not r["success"]:
                     f.write(f"- **{r['model']}** [{r['category']}]: {r['prompt'][:50]}... (Score: {r['achieved_quality']}/{r['base_quality']})\n")

        print(f"\n[DONE] Comparative report generated: {report_file}")
    except Exception as e:
        print(f"Error generating report: {e}")

if __name__ == "__main__":
    run_comprehensive_tests()

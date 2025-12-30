"""
API-Driven Prompt Migration
Uses an external API for prompt refinement when quality drops.
"""
import main
import json
import requests  # Assuming requests is used
from main import groq_llama_31_8b_instant, groq_qwen_32b, extract_json_from_response, JUDGE_SYSTEM_PROMPT

# ---------------------------------------------------------
# 🔧 USER CONFIGURATION: PASTE YOUR API DETAILS HERE
# ---------------------------------------------------------
def call_refinement_api(current_prompt, base_model, shifted_model, failure_reason):
    """
    Calls the external API to refine the prompt using specific QA context.
    
    Args:
        current_prompt: The prompt that needs refinement.
        base_model: Name of the original high-quality model.
        shifted_model: Name of the new target model.
        failure_reason: Explanation from the judge on why the shifted model failed.
    """
    # TODO: REPLACE THIS WITH YOUR ACTUAL API CALL
    print("⚠ CALLING EXTERNAL API (MOCKED) ⚠")
    
    # Constructing the Q&A pairs as requested
    payload = {
        "prompt": current_prompt,
        "qa_pairs": [
            {
                "question": "What was the model used before and what is the model used now?",
                "answer": f"Used before: {base_model}. Used now: {shifted_model}."
            },
            {
                "question": "What is lacking in the migrated model?",
                "answer": failure_reason
            }
        ]
    }
    
    print(f"  [API Payload Debug] QA Pairs: {json.dumps(payload['qa_pairs'], indent=2)}")
    
    try:
        url = "https://thinkvelocity.in/dev/test/refine/chat"
        headers = {"Content-Type": "application/json"}
        
        print(f"  ⚡ POST {url} ...")
        response = requests.post(url, json=payload, headers=headers, timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            if "enhanced_prompt" in data:
                return data["enhanced_prompt"]
            else:
                print(f"  ⚠ API Error: 'enhanced_prompt' key missing. Response keys: {list(data.keys())}")
                return current_prompt
        else:
            print(f"  ❌ API Error {response.status_code}: {response.text}")
            return current_prompt
            
    except Exception as e:
        print(f"  ❌ Request Failed: {e}")
        return current_prompt 

# ---------------------------------------------------------

def run_api_migration(prompt, shifted_model_name="Groq_Moonshot_K2", iterations=5):
    print(f"🚀 Starting API-Driven Migration for: '{prompt[:30]}...'")
    
    # 1. Base Model Baseline
    print("Getting output from base model...")
    base_output = groq_llama_31_8b_instant(prompt)
    
    # Evaluate Base
    base_eval_prompt = f"Evaluate execution of: {prompt}\nOutput: {base_output}\nReturn JSON {{'score': 0-10, 'reason': '...'}}"
    base_eval = main.extract_json_from_response(groq_qwen_32b(base_eval_prompt, system_prompt=main.JUDGE_SYSTEM_PROMPT))
    base_quality = base_eval.get("score", 0)
    print(f"Base Quality: {base_quality}/10")

    current_prompt = prompt
    history = []

    for i in range(iterations):
        print(f"\nIteration {i+1}...")
        
        # Run Shifted Model
        shifted_output = main.groq_moonshot_k2(current_prompt)
        
        # Compare
        eval_prompt = f"""
        ORIGINAL TASK: {prompt}
        BASE OUTPUT (Score {base_quality}): {base_output}
        SHIFTED OUTPUT: {shifted_output}
        
        Compare correctness and return JSON {{'score': 0-10, 'reason': '...'}}
        """
        eval_result = main.extract_json_from_response(groq_qwen_32b(eval_prompt, system_prompt=main.JUDGE_SYSTEM_PROMPT))
        score = eval_result.get("score", 0)
        
        print(f"Score: {score}/{base_quality} | Reason: {eval_result['reason']}")
        
        if score >= base_quality:
            print("✅ Success! Target quality reached.")
            # return  # <--- COMMENTED OUT FOR DEMO MODE
            print("⚠️ DEMO MODE: Continuining to trigger API anyway...")
            
        # ⚡ USE EXTERNAL API FOR REFINEMENT ⚡
        print("📉 Score low. invoking Refinement API...")
        try:
            # Pass dynamic values to the API construction logic
            new_prompt = call_refinement_api(
                current_prompt=current_prompt,
                base_model="Groq_LLaMA_3.1_8B", # Assuming this is base
                shifted_model=shifted_model_name,
                failure_reason=eval_result['reason']
            )
            current_prompt = new_prompt
            print(f"→ API returned new prompt:\n  '{new_prompt[:80]}...'")
            print("↺ Applying new prompt to next iteration...")
        except Exception as e:
            print(f"❌ API Call Failed: {e}")
            break

if __name__ == "__main__":
    test_prompts = [
        "A farmer has 17 sheep. All but 9 die. How many are left?",
        "Write a Python function to validate an email address using regex.",
        "Explain the difference between TCP and UDP to a 5-year-old.",
        "Draft a formal email to a client delaying the project by 2 weeks."
    ]
    
    print(f"🚀 Testing {len(test_prompts)} prompts with API Migration...")
    
    import groq
    
    try:
        for p in test_prompts:
            print(f"\n\n{'='*60}")
            print(f"PROMPT: {p}")
            print(f"{'='*60}")
            run_api_migration(p)
            # Basic spacer to avoid hitting limits instantly
            time.sleep(1)
            
    except groq.RateLimitError as e:
        print(f"\n\n🛑 GROQ RATE LIMIT REACHED: {e}")
        print("   The script has paused to prevent further errors. Please try again in a few minutes.")
    except Exception as e:
        print(f"\n\n❌ UNEXPECTED ERROR: {e}")

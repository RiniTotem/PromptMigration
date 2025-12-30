import json
import os
from openai import OpenAI
from groq import Groq
from dotenv import load_dotenv
from prompt_knowledge_base import analyze_prompt_patterns

load_dotenv()

# -------------------------------
# Model wrapper functions
# -------------------------------
def openai_gpt4o_mini(prompt: str, system_prompt: str | None = None, temperature=0.7) -> str:
    client = OpenAI()
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        temperature=temperature
    )
    return response.choices[0].message.content


def groq_qwen_32b(prompt: str, system_prompt: str | None = None, temperature=0.7) -> str:
    """Qwen 2.5 72B: Used as judge for reliable evaluation and strong reasoning capabilities."""
    client = Groq()
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})
    response = client.chat.completions.create(
        model="qwen/qwen3-32b",
        messages=messages,
        temperature=temperature
    )
    return response.choices[0].message.content

def groq_llama_31_8b_instant(prompt: str, system_prompt: str | None = None, temperature=0.7) -> str:
    client = Groq()
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=messages,
        temperature=temperature
    )
    return response.choices[0].message.content

def groq_moonshot_k2(prompt: str, system_prompt: str | None = None, temperature=0.7) -> str:
    """Moonshot AI Kimi K2 (via Groq)"""
    client = Groq()
    messages = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})
    response = client.chat.completions.create(
        model="moonshotai/kimi-k2-instruct",
        messages=messages,
        temperature=temperature
    )
    return response.choices[0].message.content

# -------------------------------
# Judge system prompt
# -------------------------------
JUDGE_SYSTEM_PROMPT = """
You are an expert evaluator of AI model outputs for production workflows.

You will be given:
1. The original user prompt (the task to accomplish)
2. Base model output and its quality score
3. Shifted model output (potentially from a modified prompt)

Your evaluation process:

**Step 1: Determine if the task is independently solvable**
- Independently solvable: Math problems, logic puzzles, factual questions, code execution tasks
- Context-dependent: Workflow-specific tasks, creative writing, explanations requiring domain context

**Step 2: Evaluate accordingly**

**For independently solvable tasks:**
1. Solve the problem yourself using chain-of-thought reasoning
2. Compare both outputs against your solution for correctness
3. Score based on correctness first, then completeness and clarity
4. If both outputs are wrong, score them low (0-4)
5. If one is correct and one is wrong, the correct one scores higher

**For context-dependent tasks:**
1. Evaluate if the shifted model output accomplishes the SAME TASK with EQUAL OR BETTER QUALITY
2. Focus on:
   - Correctness: Is the information accurate given the context?
   - Completeness: Does it address all aspects of the task?
   - Usefulness: Would this output satisfy the user's needs?
3. Ignore:
   - Stylistic differences (verbosity, formatting, tone)
   - Minor structural variations
   - Different examples or analogies (if equally valid)

Return ONLY valid JSON in this format:
{
  "score": number (0-10),
  "reason": "brief explanation focusing on correctness (if applicable) and task completion quality"
}
"""

# -------------------------------
# Prompt Directory Utility
# -------------------------------
PROMPT_DIR_FILE = "prompt_directory.json"

def load_prompt_directory() -> dict:
    if os.path.exists(PROMPT_DIR_FILE):
        with open(PROMPT_DIR_FILE, "r") as f:
            return json.load(f)
    return {}

def save_prompt_directory(directory: dict):
    with open(PROMPT_DIR_FILE, "w") as f:
        json.dump(directory, f, indent=2)

def extract_json_from_response(response: str) -> dict:
    """Extract JSON from a response that might contain markdown code blocks or extra text."""
    # Try to parse directly first
    try:
        return json.loads(response)
    except json.JSONDecodeError:
        pass
    
    # Try to extract JSON from markdown code blocks
    import re
    json_pattern = r'```(?:json)?\s*({.*?})\s*```'
    matches = re.findall(json_pattern, response, re.DOTALL)
    if matches:
        try:
            return json.loads(matches[0])
        except json.JSONDecodeError:
            pass
    
    # Try to find JSON object in the text
    json_obj_pattern = r'{\s*"score"\s*:\s*\d+\s*,\s*"reason"\s*:\s*"[^"]*"\s*}'
    matches = re.findall(json_obj_pattern, response, re.DOTALL)
    if matches:
        try:
            return json.loads(matches[0])
        except json.JSONDecodeError:
            pass
    
    # If all else fails, return error
    return {"score": 0, "reason": "Failed to parse judge output", "raw": response[:200]}

# -------------------------------
# Enhanced Prompt Migration
# -------------------------------
def migrate_prompt_with_base(
    prompt: str,
    shifted_model_name: str,
    shifted_model_fn,
    base_system_prompt: str | None = None,
    shifted_system_prompt: str | None = None,
    iterations: int = 5,
    temperature: float = 0.7
) -> dict:
    """
    Migrates a prompt from a base model to a shifted model while maintaining quality.
    
    The base model can be any model (GPT, Gemini, etc.) - it establishes the quality baseline.
    The system then iteratively adapts the prompt to make the shifted model achieve equal quality.
    
    Use case: Switch models in production workflows without quality degradation.
    """
    prompt_directory = load_prompt_directory()
    history = []
    
    # Load knowledge base for this model to inform the modifier
    try:
        from prompt_knowledge_base import load_knowledge_base
        knowledge_base = load_knowledge_base(shifted_model_name)
    except Exception:
        knowledge_base = {}


    # 1️⃣ Get base model output (Groq)
    print("Getting output from base model (Groq)...")
    base_output = groq_llama_31_8b_instant(prompt, system_prompt=base_system_prompt)
    print("Base model output:\n", base_output)
    
    # 2️⃣ Evaluate base output for quality
    base_eval_prompt = f"""
Original prompt: {prompt}
Base model output: {base_output}

Evaluate this output for correctness, completeness, and clarity.
Return only valid JSON in format: {{"score": number (0-10), "reason": "short explanation"}}
"""
    base_eval_str = groq_qwen_32b(base_eval_prompt, system_prompt=JUDGE_SYSTEM_PROMPT, temperature=0)
    print(f"\n[DEBUG] Base eval raw response:\n{base_eval_str}\n")
    base_eval = extract_json_from_response(base_eval_str)
    base_quality = base_eval.get("score", 0)

    print(f"Base model quality score: {base_quality}")

    # 3️⃣ Fetch prior modification if exists
    model_data = prompt_directory.get(shifted_model_name, {})
    prior_modifications = model_data.get(prompt, {}).get("modifications", [])
    current_prompt = prior_modifications[-1]["modified_prompt"] if prior_modifications else prompt

    achieved_quality = 0

    # 4️⃣ Iteratively migrate to shifted model
    for i in range(iterations):
        print(f"Iteration {i+1} for shifted model '{shifted_model_name}'...")
        shifted_output = shifted_model_fn(current_prompt, system_prompt=shifted_system_prompt)
        print(f"Shifted Model Output:\n{shifted_output}\n")

        # Judge shifted model output against base quality
        eval_prompt = f"""
ORIGINAL TASK: {prompt}

BASE MODEL OUTPUT (Quality: {base_quality}/10):
{base_output}

SHIFTED MODEL OUTPUT (using modified prompt):
{shifted_output}

QUESTION: Does the shifted model output accomplish the original task with quality equal to or better than {base_quality}/10?

Evaluate based on correctness, completeness, and usefulness for the original task.
Ignore stylistic differences - focus on whether it solves the same problem equally well.

Return only valid JSON as per the judge system.
"""
        eval_result_str = groq_qwen_32b(eval_prompt, system_prompt=JUDGE_SYSTEM_PROMPT, temperature=0)
        print(f"\n[DEBUG] Iteration {i+1} eval raw response:\n{eval_result_str}\n")
        eval_result = extract_json_from_response(eval_result_str)
        achieved_quality = eval_result.get("score", 0)

        history.append({"prompt": current_prompt, "quality": achieved_quality, "reason": eval_result["reason"]})
        print(f"  → Quality: {achieved_quality}/{base_quality} | Reason: {eval_result['reason']}")

        # Stop if target quality achieved
        if achieved_quality >= base_quality:
            print(f"✓ Target quality reached!")
            break

        # Check for plateau (Disabled)
        # if len(history) >= 2 and history[-1]['quality'] == history[-2]['quality']:
        #     print(f"⚠ Quality plateaued at {achieved_quality}/{base_quality}. Stopping early.")
        #     break

        # Suggest prompt modification
        mod_prompt = f"""
ORIGINAL TASK: {prompt}

TARGET MODEL: {shifted_model_name}

BASE MODEL OUTPUT (Quality: {base_quality}/10):
{base_output}

CURRENT PROMPT BEING USED: {current_prompt}

SHIFTED MODEL OUTPUT (Quality: {achieved_quality}/10):
{shifted_output}

EVALUATION FEEDBACK:
{eval_result['reason']}

The shifted model ({shifted_model_name}) scored {achieved_quality}/10 vs target {base_quality}/10.

Analyze why the shifted model's output fell short:
- What information is missing or incorrect?
- What aspects of the task were not fully addressed?
- What could make the output more useful?
- Are there specific patterns this model ({shifted_model_name}) struggles with?

AVAILABLE KNOWLEDGE BASE INSIGHTS FOR THIS MODEL:
- Top successful techniques: {', '.join(knowledge_base.get('top_techniques', [])[:3]) if knowledge_base else 'None yet'}
- Recommendations: {', '.join(knowledge_base.get('recommendations', [])[:3]) if knowledge_base else 'None yet'}

Create a modified prompt that guides the {shifted_model_name} model to:
1. Include missing information
2. Improve accuracy on weak areas
3. Match the completeness of the base model output
4. Use techniques suitable for this specific model architecture (if known)

Return ONLY the modified prompt as plain text, no explanations.

CRITICAL INSTRUCTIONS:
- The modified prompt must remain a PROMPT (a request for action).
- Do NOT include the answer, solution, or specific data values from the Base Model Output.
- Do NOT write "The answer is X".
- Instead, write instructions like "Calculate X by doing Y" or "Ensure you consider Z".
"""
        current_prompt = groq_llama_31_8b_instant(mod_prompt, temperature=temperature)

    # Update prompt directory
    if shifted_model_name not in prompt_directory:
        prompt_directory[shifted_model_name] = {}
    if prompt not in prompt_directory[shifted_model_name]:
        prompt_directory[shifted_model_name][prompt] = {"modifications": []}

    prompt_directory[shifted_model_name][prompt]["modifications"].append({
        "modified_prompt": current_prompt,
        "achieved_quality": achieved_quality,
        "history": history,
        "insights": analyze_prompt_patterns(history) # Store insights directly
    })
    save_prompt_directory(prompt_directory)
    
    # Also update the aggregate knowledge base
    try:
        from prompt_knowledge_base import save_knowledge_base
        # Use Qwen for generating insights as it's our smart judge/reasoner
        save_knowledge_base(shifted_model_name, prompt_directory, insight_fn=groq_qwen_32b)
        print(f"✓ Knowledge base updated for {shifted_model_name}")
    except ImportError:
        print("⚠ Could not update knowledge base (prompt_knowledge_base.py not found)")
    except Exception as e:
        print(f"⚠ Could not update knowledge base: {e}")

    return {
        "base_output": base_output,
        "base_quality": base_quality,
        "final_prompt": current_prompt,
        "achieved_quality": achieved_quality,
        "modification_history": history
    }

# -------------------------------
# Example Usage
# -------------------------------
if __name__ == "__main__":
    base_prompt = "A box has 7 red balls, 5 blue balls, and 4 green balls. You remove 3 red balls and 2 blue balls, then add 6 yellow balls and 1 red ball. Next, you remove exactly 5 balls at random and set them aside without looking. Then you add 2 blue balls and 3 green balls, and finally remove 4 balls that are not green. How many green balls are definitely still in the box at the end? Give a single integer"
    
    result = migrate_prompt_with_base(
        prompt=base_prompt,
        shifted_model_name="Groq_Moonshot_K2",
        shifted_model_fn=groq_moonshot_k2,
        base_system_prompt=None,
        shifted_system_prompt=None,
        iterations=5
    )

    print("Base Output:\n", result["base_output"])
    print("Base Quality:", result["base_quality"])
    print("Final Prompt:\n", result["final_prompt"])
    print("Achieved Quality:", result["achieved_quality"])
    print("Modification History:", result["modification_history"])

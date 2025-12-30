"""
Prompt Knowledge Base - Extracts prompting insights from migration history
"""
import json
import os
from collections import defaultdict

KNOWLEDGE_BASE_FILE = "model_knowledge_base.json"

def load_knowledge_base(model_name: str) -> dict:
    """Load insights for a specific model."""
    if os.path.exists(KNOWLEDGE_BASE_FILE):
        with open(KNOWLEDGE_BASE_FILE, "r") as f:
            kb = json.load(f)
            return kb.get(model_name, {})
    return {}

def analyze_prompt_patterns(history: list, insight_fn=None) -> dict:
    """
    Analyzes iteration history to extract prompting patterns that work.
    
    Returns actionable insights like:
    - What techniques improved quality
    - What patterns to avoid
    - Optimal prompt structure for this model
    """
    insights = {
        "successful_techniques": [],
        "failure_patterns": [],
        "quality_improvements": [],
        "recommended_structure": ""
    }
    
    if not history:
        return insights
    
    # Track quality progression
    qualities = [h["quality"] for h in history]
    
    # Identify what improved quality
    if len(history) == 1 and history[0]["quality"] >= 8:
        # Zero-shot success!
        insights["successful_techniques"].append({
            "quality_gain": history[0]["quality"],
            "change": "Zero-shot prompt structure",
            "reason": "Succeeded on first attempt"
        })
        insights["quality_improvements"].append({
            "quality_gain": history[0]["quality"],
            "change": "Effective zero-shot prompting",
            "reason": "High initial quality"
        })

    for i in range(1, len(history)):
        prev_quality = qualities[i-1]
        curr_quality = qualities[i]
        
        if curr_quality > prev_quality:
            prev_prompt = history[i-1]["prompt"]
            curr_prompt = history[i]["prompt"]
            
            # Extract what changed with LLM if available
            change_desc = extract_prompt_diff(prev_prompt, curr_prompt)
            if insight_fn:
                llm_insight = generate_llm_insight(prev_prompt, curr_prompt, insight_fn)
                if llm_insight:
                    change_desc = llm_insight

            improvement = {
                "quality_gain": curr_quality - prev_quality,
                "change": change_desc,
                "reason": history[i]["reason"]
            }
            insights["quality_improvements"].append(improvement)
    
    # Identify failure patterns (quality decreased or plateaued)
    for i in range(1, len(history)):
        if qualities[i] <= qualities[i-1]:
            insights["failure_patterns"].append({
                "prompt": history[i]["prompt"],
                "reason": history[i]["reason"]
            })
            
    # Simple recommendation generation based on improvements
    if insights["quality_improvements"]:
        best_improvement = max(insights["quality_improvements"], key=lambda x: x["quality_gain"])
        insights["recommended_structure"] = f"Focus on: {best_improvement['change']}"
    
    return insights

def extract_prompt_diff(old_prompt: str, new_prompt: str) -> str:
    """Extract what was added/changed between prompts."""
    # Simple heuristic: find new phrases
    old_words = set(old_prompt.lower().split())
    new_words = set(new_prompt.lower().split())
    added = new_words - old_words
    
    if added:
        added_list = list(added)
        # Try to find coherent phrases if possible, but for now just words
        return f"Added concepts: {', '.join(added_list[:5])}..."
    return "Structural refinement"

def generate_llm_insight(old_prompt: str, new_prompt: str, insight_fn) -> str:
    """Use an LLM to extract the high-level prompting technique."""
    prompt = f"""
COMPARE THESE TWO PROMPTS AND EXTRACT THE KEY IMPROVEMENT TECHNIQUE.

PROMPT A (Lower Quality):
{old_prompt}

PROMPT B (Higher Quality):
{new_prompt}

TASK:
Identify the single most effective prompting technique used in Prompt B that was missing or worse in Prompt A.
Focus on the *principle* (e.g., "Chain of thought", "Role prompting", "Negative constraints", "Few-shot examples").
Do NOT simply list added words. Generalize the technique.

OUTPUT FORMAT:
Return ONLY the technique name/description in 3-7 words.
Example: "Use explicit step-by-step reasoning instructions"
"""
    try:
        raw = insight_fn(prompt).strip()
        # Remove <think> blocks
        import re
        clean = re.sub(r'<think>.*?</think>', '', raw, flags=re.DOTALL).strip()
        return clean.replace('"', '')
    except Exception:
        return None

def extract_model_best_practices(model_name: str, prompt_directory: dict, insight_fn=None) -> dict:
    """
    Aggregates learnings across all prompts for a specific model.
    """
    model_data = prompt_directory.get(model_name, {})
    
    all_successful_techniques = []
    all_failures = []
    
    for prompt, data in model_data.items():
        for modification in data.get("modifications", []):
            history = modification.get("history", [])
            insights = analyze_prompt_patterns(history, insight_fn)
            all_successful_techniques.extend(insights["quality_improvements"])
            all_failures.extend(insights["failure_patterns"])
    
    # Aggregate patterns
    technique_frequency = defaultdict(int)
    for improvement in all_successful_techniques:
        technique_frequency[improvement["change"]] += 1
    
    # Sort by frequency
    top_techniques = sorted(
        technique_frequency.items(), 
        key=lambda x: x[1], 
        reverse=True
    )[:5]
    
    return {
        "model": model_name,
        "top_techniques": [t[0] for t in top_techniques],
        "common_failures": [f["reason"] for f in all_failures[:3]],
        "total_tests": len(model_data),
        "recommendations": generate_recommendations(top_techniques)
    }

def generate_recommendations(top_techniques: list) -> list:
    """Generate actionable recommendations based on successful patterns."""
    recommendations = []
    
    for technique, frequency in top_techniques:
        if "step-by-step" in technique.lower():
            recommendations.append("Use explicit step-by-step instructions")
        if "example" in technique.lower():
            recommendations.append("Include concrete examples")
        if "clarify" in technique.lower() or "specific" in technique.lower():
            recommendations.append("Be more specific and explicit in requirements")
        if "worst-case" in technique.lower():
            recommendations.append("For logic problems, explicitly ask for worst-case analysis")
            
    if not recommendations:
        recommendations.append("Be specific and provide clear constraints")
    
    return list(set(recommendations))  # Remove duplicates

def save_knowledge_base(model_name: str, prompt_directory: dict, output_file: str = KNOWLEDGE_BASE_FILE, insight_fn=None):
    """Save extracted insights to a knowledge base file."""
    best_practices = extract_model_best_practices(model_name, prompt_directory, insight_fn)
    
    # Load existing knowledge base
    if os.path.exists(output_file):
        with open(output_file, "r") as f:
            knowledge_base = json.load(f)
    else:
        knowledge_base = {}
    
    # Update with new insights
    knowledge_base[model_name] = best_practices
    
    # Save
    with open(output_file, "w") as f:
        json.dump(knowledge_base, f, indent=2)
    
    return best_practices

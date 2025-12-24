# Prompt Migration Engine

A Python playground for **testing and comparing prompts** across different language models. The current implementation focuses on evaluating how well a prompt designed for Gemini transfers to a smaller local model (Gemma3 via Ollama) for QA/content‑audit workflows.

The automation we are experimenting with is shown below (originally implemented using a Google Gemini workflow and spreadsheet integration):

<img width="1600" height="900" alt="image" src="https://github.com/user-attachments/assets/dcede781-6ac7-44a2-8978-21ecbaf82832" />


## Features

- **Gemini vs Gemma3 evaluation**: End-to-end pipeline to compare structured-output quality and latency
- **Prompt templates**: Separate source and target prompts so you can experiment with manual prompt migration
- **Experimental PromptBridge module**: Early, work-in-progress implementation of the MAP-RPE prompt migration idea (research / future work, not production-ready)
- **Evaluation rubric**: Built-in checks for required fields like `author_full_name`, `word_count`, and `mentions_pce`
- **Metrics & reporting**: JSON and Markdown summaries for easy review by non-technical stakeholders

## Project Structure

```
prompt-migration-engine/
├── README.md
├── requirements.txt
├── config/
│   └── models.yaml          # Model configuration
├── data/
│   ├── eval_examples.jsonl  # Evaluation examples
│   └── prompts/
│       ├── source_gemini.txt           # Original source prompt
│       ├── target_ollama.txt           # Manual target prompt
│       └── target_adapted_promptbridge.txt  # Auto-generated adapted prompt
├── src/
│   ├── models/
│   │   ├── base.py              # Base model interface
│   │   ├── gemini_client.py     # Gemini API wrapper
│   │   └── ollama_client.py     # Ollama wrapper
│   └── engine/
│       ├── migration_engine.py  # Core migration logic
│       ├── evaluation.py        # Evaluation rubric
│       └── prompt_bridge.py     # PromptBridge framework (MAP-RPE)
├── scripts/
│   ├── run_eval.py              # CLI evaluation script
│   └── run_prompt_bridge.py     # PromptBridge calibration & transfer
└── outputs/
    ├── prompt_bridge_mapping.json           # Learned transformation mapping
    ├── promptbridge_transfer_results.json   # Transfer results
    └── gemini_vs_<model>.jsonl              # Evaluation results
```

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Gemini API Key

Set your Gemini API key as an environment variable:

```bash
# Linux/Mac
export GEMINI_API_KEY='your-api-key-here'

# Windows PowerShell
$env:GEMINI_API_KEY='your-api-key-here'
```

### 3. Install and Start Ollama

Download and install Ollama from [ollama.ai](https://ollama.ai)

Pull the required models:
```bash
# Required: GPT-OSS for source/reflection model (20B parameters, ~14GB)
ollama pull gpt-oss

# Required: Target model for migration
ollama pull gemma3:1b

# Optional: Alternative models
ollama pull llama3.1:8b
ollama pull qwen2.5:7b
```

Ollama runs automatically on `http://localhost:11434`

## Usage

### Method 1: Gemini vs Gemma3 Evaluation (Current, Tested Path)

This is the **main experiment that is already implemented and validated**.

Run the evaluation comparing Gemini to a local Ollama model:

```bash
python scripts/run_eval.py
```

**What this does:**
- Uses `data/prompts/source_gemini.txt` as the source prompt for Gemini
- Uses `data/prompts/target_ollama.txt` as the adapted prompt for the Ollama model
- Runs over the examples in `data/eval_examples.jsonl`
- Saves detailed per-example outputs and an aggregate summary under `outputs/`

After it runs, you can look at:
- `outputs/gemini_vs_gemma3-1b.jsonl` – raw outputs for each example
- `outputs/gemini_vs_gemma3-1b_summary.json` – aggregate metrics
- `outputs/Evaluation_Report_Gemini_vs_Gemma3.md` – human-readable report

This is the path you should demo to a manager or stakeholder.

### Method 2: Experimental PromptBridge (Work in Progress)

The repository also contains an **experimental implementation** of the PromptBridge algorithm. It is intended for research/testing for ow and has **not** been fully run or tuned end-to-end.

To experiment locally (if you have time/resources):

```bash
python scripts/run_prompt_bridge.py --mode both
```

**Important notes:**
- This may be slow, especially with `gpt-oss` as the reflection model
- Results are exploratory and **should not be presented as finalized migration success**
- Use this only if you explicitly want to tinker with the PromptBridge idea

### Custom Ollama Model

Specify a different Ollama model for the evaluation pipeline:

```bash
# Linux/Mac
export OLLAMA_MODEL='llama3.2:3b'
python scripts/run_eval.py

# Windows PowerShell
$env:OLLAMA_MODEL='phi3:mini'
python scripts/run_eval.py
```

### Output Files & Expected Results

#### PromptBridge Outputs

**1. `outputs/prompt_bridge_mapping.json`**
- Learned transformation pattern from source → target model
- Contains optimized prompt pairs from calibration
- Used for zero-shot adaptation to new tasks

**Example structure:**
```json
{
  "source_model": "gpt-oss",
  "target_model": "gemma3:1b",
  "pattern": "Transformation rules learned from calibration...",
  "pairs": [
    {
      "task": "Blog Alignment 1",
      "source_prompt": "Optimized prompt for gpt-oss...",
      "target_prompt": "Optimized prompt for gemma3:1b...",
      "source_score": 0.75,
      "target_score": 0.625
    }
  ]
}
```

**2. `outputs/promptbridge_transfer_results.json`**
- Results from applying adapted prompts to unseen examples
- Compares source model output vs. target model output

**3. `data/prompts/target_adapted_promptbridge.txt`**
- Auto-generated prompt for target model
- Created by applying learned transformation to source prompt

#### Evaluation Outputs

**1. `outputs/gemini_vs_<model>.jsonl`**
- Detailed results for each example
- Line-by-line comparison of outputs

**2. `outputs/gemini_vs_<model>_summary.json`**
- Aggregate performance metrics

### Metrics Explained

**PromptBridge Metrics:**
- **Calibration Score**: Quality score (0-1) for optimized prompts on alignment tasks
  - Measures JSON format, required fields (author, word_count, pce)
  - Higher = better structured output
- **Source Score**: How well the source model performs with optimized prompt
- **Target Score**: How well the target model performs with optimized prompt
- **Score Retention**: `(target_score / source_score) × 100%`
  - Goal: ≥80% retention after migration

**Evaluation Metrics:**
- **avg_source_latency_ms**: Average generation time for source model
- **avg_target_latency_ms**: Average generation time for target model
- **latency_speedup**: How much faster the target model is (e.g., 2.5x)
- **avg_text_similarity**: Jaccard similarity between outputs (0-1)
- **avg_source_score**: Source model rubric score (0-1)
- **avg_target_score**: Target model rubric score (0-1)
- **score_retention**: Percentage of quality retained in migration

## Expected Results

This repository is primarily an **experiment harness**, not a finished product. The numbers you see will depend on the models, hardware, and prompts you use.

### For the Gemini vs Gemma3 evaluation (`run_eval.py`)

When you run `python scripts/run_eval.py`, you can expect:

- Side-by-side outputs for Gemini and the Ollama model on the same blog posts
- Metrics such as:
  - `avg_source_latency_ms` / `avg_target_latency_ms`
  - `avg_source_score` / `avg_target_score`
  - `score_retention` (how much quality the target keeps relative to Gemini)
- A Markdown report (`outputs/Evaluation_Report_Gemini_vs_Gemma3.md`) you can share with non-technical reviewers

These results should be described as **experimental measurements**, not guarantees.

### For the PromptBridge experiments (optional)

Any PromptBridge-related outputs (mapping files, adapted prompts, transfer results) are:

- **Experimental / work in progress**
- Intended to test whether the research idea is feasible in this codebase
- Not yet benchmarked or validated enough to claim “successful migration”

You can safely mention PromptBridge as **ongoing research** or **future work**, not as a completed migration pipeline.

## Customization

### Adjust PromptBridge Performance

Edit `src/engine/prompt_bridge.py` to tune the optimization:

```python
# Faster calibration (lower quality)
max_iterations=1,  # Reduce from 2
local_steps=1      # Keep at 1

# Better calibration (slower)
max_iterations=3,  # Increase from 2
local_steps=2      # Increase from 1
```

Edit `scripts/run_prompt_bridge.py` to change alignment tasks:

```python
# More alignment tasks (slower, better pattern learning)
for i in range(min(3, len(all_examples)))  # Change from 1 to 3

# Fewer alignment tasks (faster, may miss patterns)
for i in range(min(1, len(all_examples)))  # Keep at 1 for speed
```

### Add New Evaluation Examples

Edit `data/eval_examples.jsonl`:

```json
{"id": "example_id", "input_text": "Your blog post text...", "ground_truth": "{\"author_full_name\": \"...\", ...}"}
```

### Modify Prompt Templates

Edit templates in `data/prompts/`:
- `source_gemini.txt` - Source model prompt
- `target_ollama.txt` - Target model prompt

Use `{input}` as a placeholder for the example text.

### Customize Evaluation Rubric

Edit `src/engine/evaluation.py` to add new evaluation functions:

```python
def my_custom_check(answer: str) -> float:
    """Your evaluation logic."""
    return 1.0 if condition else 0.0

RUBRIC["my_check"] = my_custom_check
```

## Use Cases

This engine is intended as a **research and experimentation sandbox** for:
- **Model comparison**: Compare Gemini vs Gemma (and other models) on the same QA task
- **Prompt experimentation**: Try different source/target prompt designs and see how they affect extraction quality
- **Prototype prompt migration**: Explore ideas like PromptBridge, with the understanding that this path is still under active development
- **Cost/latency exploration**: Get a feel for trade-offs between cloud models and local models
- **Content QA**: Extract structured data from unstructured blog posts
- **Batch processing**: Evaluate multiple examples efficiently

## Methodology: PromptBridge Framework (Experimental)

This project includes an early implementation inspired by the PromptBridge approach from recent research:

1. **Calibration Phase** (MAP-RPE):
   - Uses reflective prompt evolution to optimize prompts for both models
   - Learns what changes are needed when migrating between models
   - Creates a transformation mapping (source → target)

2. **Transfer Phase**:
   - Applies the learned transformation to new tasks
   - Zero-shot adaptation (no additional training needed)
   - Preserves intent while adapting to target model's style

3. **Current Status**:
   - The code is **experimental** and may require further tuning
   - It is suitable for internal testing and prototyping
   - It should **not** be presented as a fully validated migration pipeline yet

## Requirements

- Python 3.8+
- Ollama installed and running locally
- **Recommended**: 16GB+ RAM (for gpt-oss:20b model)
- **Optional**: Gemini API key (for comparison with cloud models)

### Model Requirements
- **gpt-oss** (~14GB): Source/reflection model for PromptBridge
- **gemma3:1b** (~1GB): Target model for migration
- Disk space: ~20GB for all models

## Troubleshooting

### Slow Performance
- **Issue**: Calibration taking >30 minutes
- **Solution**: Reduce `max_iterations` and `local_steps` in `prompt_bridge.py`
- **Alternative**: Use smaller reflection model (e.g., `llama3.1:8b` instead of `gpt-oss`)

### Out of Memory
- **Issue**: Ollama crashes during gpt-oss inference
- **Solution**: Use smaller model like `qwen2.5:7b` or `mistral:7b`
- **Alternative**: Close other applications to free RAM

### KeyError in Calibration
- **Issue**: `KeyError: 'author_full_name'` during prompt evolution
- **Solution**: Already handled by auto-escaping braces in `_extract_prompt()`
- **Fallback**: Script uses parent prompt if generated prompt is invalid

### Validation Errors
- **Issue**: Generated prompts missing `{input}` placeholder
- **Solution**: Auto-validation ensures `{input}` is preserved
- **Check**: Review `data/prompts/target_adapted_promptbridge.txt` for correct format

## License

This project is open source and available for use and modification.

# Quick Start Guide

## What This Does

This engine evaluates how well local small models (Ollama) can replace Gemini for your blog QA tasks:
- **Extract author names** from your blog posts
- **Count words** in each blog
- **Detect PCE mentions** (e.g., "pce.ac.in", "Pillai College of Engineering")

**Your 10 blog files** in `Blogs/` folder are ready to be evaluated!

## 1. Install Dependencies

```powershell
pip install -r requirements.txt
```

## 2. Set Up Gemini API Key

Get your API key from: https://makersuite.google.com/app/apikey

```powershell
$env:GEMINI_API_KEY='your-actual-api-key-here'
```

## 3. Install Ollama (if not already installed)

Download from: https://ollama.ai/download

Then pull a small model:
```powershell
ollama pull llama3.2:1b
```

## 4. Run Your First Evaluation

```powershell
python scripts/run_eval.py
```

## 5. Try Different Models

Test with larger Ollama models:
```powershell
# Try 3B parameter model
$env:OLLAMA_MODEL='llama3.2:3b'
python scripts/run_eval.py

# Try Phi-3 mini
$env:OLLAMA_MODEL='phi3:mini'
python scripts/run_eval.py

# Try Qwen 0.5B
ollama pull qwen2:0.5b
$env:OLLAMA_MODEL='qwen2:0.5b'
python scripts/run_eval.py
```

## 6. Check Results

Results are saved in the `outputs/` folder:
- Detailed results: `gemini_vs_<model>.jsonl`
- Summary metrics: `gemini_vs_<model>_summary.json`

## Next Steps

1. **Add your own examples**: Edit `data/eval_examples.jsonl`
2. **Customize prompts**: Modify files in `data/prompts/`
3. **Adjust rubric**: Edit `src/engine/evaluation.py`
4. **Compare models**: Run evaluations with different Ollama models

## Troubleshooting

**Ollama connection error?**
- Make sure Ollama is running
- Check it's accessible at http://localhost:11434

**Gemini API error?**
- Verify your API key is set correctly
- Check you have API quota remaining

**Import errors?**
- Run from the project root directory
- Ensure all dependencies are installed

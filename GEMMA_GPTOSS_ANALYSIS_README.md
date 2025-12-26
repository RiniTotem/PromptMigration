# Blog Analysis Comparison: Gemma vs GPT-OSS

This project compares the performance of Gemma and GPT-OSS models on blog analysis tasks.

## Files Created

1. `blog_analysis_template.json` - Template for actual correct answers
2. `run_gemma_blog_analysis.py` - Script to run Gemma model on blog analysis
3. `run_gptoss_blog_analysis.py` - Script to run GPT-OSS model on blog analysis
4. `compare_models_gemma_gptoss.py` - Script to compare model results

## Setup

1. Fill in the actual correct answers in `blog_analysis_template.json`
2. Ensure Ollama is running locally with both Gemma and GPT-OSS models available

## Commands to Run

### 1. Fill in actual answers
```bash
# Edit blog_analysis_template.json and fill in the actual answers for each blog
```

### 2. Run Gemma analysis
```bash
python scripts/run_gemma_blog_analysis.py
```

### 3. Run GPT-OSS analysis
```bash
python scripts/run_gptoss_blog_analysis.py
```

### 4. Compare results
```bash
python scripts/compare_models_gemma_gptoss.py
```

## What Each Script Does

### run_gemma_blog_analysis.py
- Analyzes each blog using the Gemma model (gemma:2b)
- Checks for PCE mentions, student name matching, and word count
- Outputs results to `gemma_blog_analysis_results.json`

### run_gptoss_blog_analysis.py
- Analyzes each blog using the GPT-OSS model
- Checks for PCE mentions, student name matching, and word count
- Outputs results to `gptoss_blog_analysis_results.json`

### compare_models_gemma_gptoss.py
- Compares accuracy of both models against actual answers
- Calculates condition-specific accuracy (PCE mention, student check, word count)
- Measures output quality using text similarity
- Provides a summary comparison of both models

## Evaluation Metrics

The comparison includes:

1. **Accuracy Metrics:**
   - Condition 1: PCE mention detection accuracy
   - Condition 2: Student name matching accuracy
   - Condition 3: Word count accuracy (with 5% tolerance)

2. **Output Quality:**
   - Text similarity score between generated and expected outputs

## Expected Output

After running all scripts, you'll get a detailed comparison showing:
- Which model performs better for each condition
- Overall accuracy scores
- Output quality scores
- Winner for each metric
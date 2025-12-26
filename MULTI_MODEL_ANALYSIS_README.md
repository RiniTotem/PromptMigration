# Blog Analysis Comparison: Gemma vs GPT-OSS vs DeepSeek

This project compares the performance of Gemma, GPT-OSS, and DeepSeek models on blog analysis tasks.

## Files Created

1. `blog_analysis_template.json` - Template for actual correct answers
2. `run_gemma_blog_analysis.py` - Script to run Gemma model on blog analysis
3. `run_gptoss_blog_analysis.py` - Script to run GPT-OSS model on blog analysis
4. `run_deepseek_blog_analysis.py` - Script to run DeepSeek model on blog analysis
5. `compare_all_models.py` - Script to compare all three model results

## Setup

1. Fill in the actual correct answers in `blog_analysis_template.json`
2. Ensure Ollama is running locally with all required models available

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

### 4. Run DeepSeek analysis
```bash
python scripts/run_deepseek_blog_analysis.py
```

### 5. Compare all results
```bash
python scripts/compare_all_models.py
```

## What Each Script Does

### run_gemma_blog_analysis.py
- Analyzes each blog using the Gemma model (gemma3:1b)
- Checks for PCE mentions, student name matching, and word count
- Outputs results to `gemma_blog_analysis_results.json`

### run_gptoss_blog_analysis.py
- Analyzes each blog using the GPT-OSS model
- Checks for PCE mentions, student name matching, and word count
- Outputs results to `gptoss_blog_analysis_results.json`

### run_deepseek_blog_analysis.py
- Analyzes each blog using the DeepSeek model (deepseek-r1:latest)
- Checks for PCE mentions, student name matching, and word count
- Outputs results to `deepseek_blog_analysis_results.json`

### compare_all_models.py
- Compares accuracy of all three models against actual answers
- Calculates condition-specific accuracy (PCE mention, student check, word count)
- Measures output quality using text similarity
- Provides a summary comparison of all three models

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
- Overall performance winner
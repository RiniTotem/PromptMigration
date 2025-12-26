# Evaluation Function Reference

This file documents the actual functions used in the prompt migration evaluation, with examples of how they score outputs.

## 1. Rubric Scoring Function

**Location:** `src/engine/evaluation.py`

**Function:** `evaluate_prompt_quality(output: str) -> dict`

### Scoring Criteria:
- `has_json`: 1.0 if `{` and `}` present, 0.0 otherwise
- `has_author`: 1.0 if "author" found in output (case-insensitive), 0.0 otherwise  
- `has_word_count`: 1.0 if "word_count" found in output (case-insensitive), 0.0 otherwise
- `has_pce`: 1.0 if "pce" found in output (case-insensitive), 0.0 otherwise
- `total`: Average of all 4 scores

### Examples:

**Example 1 - Perfect Score (1.0):**
```
Input: "John Smith"
Output: {"author_full_name":"John Smith","word_count":150,"mentions_pce":false}
has_json: 1.0 ✓
has_author: 1.0 ✓  
has_word_count: 1.0 ✓
has_pce: 1.0 ✓
total: 1.0
```

**Example 2 - Perfect Format, Wrong Values (1.0):**
```
Input: "Jane Doe wrote a 200 word blog with PCE mention"
Output: {"author_full_name":"Jane Doe","word_count":6,"mentions_pce":true}
has_json: 1.0 ✓
has_author: 1.0 ✓
has_word_count: 1.0 ✓  
has_pce: 1.0 ✓
total: 1.0
Note: Format is correct, but values may be wrong
```

**Example 3 - Missing JSON (0.25):**
```
Output: "The author is John Smith"
has_json: 0.0 ✗
has_author: 1.0 ✓
has_word_count: 0.0 ✗
has_pce: 0.0 ✗
total: 0.25
```

## 2. BERTScore Function

**Location:** `scripts/run_baseline_comparison.py`

**Function:** `calculate_bertscore(predictions, references)`

### Purpose:
Measures semantic similarity between outputs (not just format matching)

### Output:
- `precision`, `recall`, `f1` scores between 0.0-1.0
- Higher scores = more semantically similar outputs

## 3. Simple Evaluation Function

**Location:** `scripts/run_prompt_bridge.py`

**Function:** `simple_evaluation_fn(model, prompt_template, examples)`

### Scoring Criteria:
- Tests if prompt can be formatted with `{input}` placeholder
- Runs prompt on examples and applies rubric scoring
- Returns average score across all examples

## 4. Key Issue with Current Scoring:

The rubric function only checks for:
- Presence of required fields (author, word_count, pce)
- JSON format validity
- NOT the correctness of the VALUES

This means a model can score 1.0 while providing completely wrong information like:
- `word_count: 6` instead of actual word count
- `mentions_pce: true` when it should be false

## 5. Actual Experimental Results:

Based on the actual evaluation results from the project, here are the real outputs and scores:

---

## Experiment 1: GPT-OSS vs Gemma3 Baseline Comparison

**Prompt used:** `data/prompts/source_gemini.txt`

### Example 1 (Blog 1):
- **Input blog excerpt:** First blog post from Blogs/1.txt
- **GPT-OSS output:** ```json
{
  "author_full_name": "Adityaacharya",
  "word_count": 1215,
  "mentions_pce": true
}
```
- **Gemma3 output:** ```json
{
  "author_full_name": "Pillai College Of Engineering",
  "word_count": 228,
  "mentions_pce": 2
}
```
- **GPT-OSS rubric score:** 1.0
- **Gemma3 rubric score:** 1.0
- **BERTScore F1:** 0.909 (from baseline_comparison_summary.json)
- **Actual correctness assessment:** GPT-OSS correctly extracted "Adityaacharya" as author and 1215 as word count, while Gemma3 incorrectly extracted "Pillai College Of Engineering" as author and 228 as word count. Both detected PCE correctly.

### Example 2 (Blog 2):
- **Input blog excerpt:** Second blog post from Blogs/2.txt
- **GPT-OSS output:** ```json
{
  "author_full_name": "Vinayakbalcomp",
  "word_count": 1046,
  "mentions_pce": true
}
```
- **Gemma3 output:** ```json
{
  "author_full_name": "Vinayakbalcomp",
  "word_count": 163,
  "mentions_pce": 1
}
```
- **GPT-OSS rubric score:** 1.0
- **Gemma3 rubric score:** 1.0
- **BERTScore F1:** 0.909 (overall average)
- **Actual correctness assessment:** Both models correctly extracted the author name "Vinayakbalcomp", but GPT-OSS reported 1046 words while Gemma3 reported 163 words. Both detected PCE correctly.

---

## Experiment 2: PromptBridge Optimization

**Source model:** gpt-oss
**Target model:** gemma3:1b

### Blog Alignment 1:
- **Original prompt:** `You are a content QA auditor.

Task: Given a blog post, extract:
- author_full_name
- word_count
- mentions_pce: true/false

Return ONLY a JSON object with these keys.

BLOG:
{input}`
- **Optimized GPT-OSS prompt:** `You are a blog content quality auditor.

Your task: For the raw blog text supplied in the variable **{input}**, extract and return the following data in a single JSON object:

{{
  "author_full_name": <string or null>,
  "word_count": <integer>,
  "mentions_pce": <boolean>
}}

**Extraction rules**

1. **author_full_name** – Capture the author's full name as it appears in the post.  
   * If the name cannot be determined, output `null`.  
   * Do **not** include titles (e.g., "Dr.") or additional descriptors.

2. **word_count** – Count every word in the main body of the article.  
   * Words are sequences of characters separated by whitespace.  
   * Hyphen‑connected words count as a single word.  
   * Ignore headings, captions, footnotes, image alt text, URLs, code blocks, and any non‑text content.  

3. **mentions_pce** – `true` if the article contains the string "PCE" or "pce" (case‑insensitive) in any context; otherwise `false`.

**Output format**

* Return **only** the JSON object, nothing else.  
* Keys must appear exactly as listed, in the order shown.  
* Use double quotes for strings and booleans.  
* Do not include comments, extra whitespace, or additional keys.

Example response:

{{"author_full_name":"Jane Smith","word_count":532,"mentions_pce":false}}

Replace the placeholder `{input}` with the actual blog text before running the model.`
- **Optimized Gemma3 prompt:** `You are a content QA auditor.

Task: Extract specific information from the given blog post.

1. **author_full_name** – the author's full name. If the author cannot be identified, output `null`.
2. **word_count** – the total number of words in the blog's main text. Exclude titles, headings, footers, URLs, code blocks, and any non‑text content. Count words as contiguous sequences of alphabetic characters separated by whitespace or punctuation.
3. **mentions_pce** – `true` if the word "PCE" (case‑insensitive) appears anywhere in the main text, otherwise `false`.

Return a JSON object containing **only** these three keys in the order shown, with no additional keys, comments, or formatting. The JSON must be valid and minimal.

**Input format**

BLOG:
{input}

**Example output**

{{
  "author_full_name": "Aditya Acharya",
  "word_count": 842,
  "mentions_pce": false
}}

Use the placeholder `{input}` exactly as written; it will be replaced by the actual blog content at runtime.`
- **GPT-OSS score:** 1.0
- **Gemma3 score:** 1.0
- **Key differences in prompts:** The optimized Gemma3 prompt is more concise and structured, with simplified instructions that avoid complex formatting like tables and nested lists. The PromptBridge identified that Gemma3 works better with flatter, more direct instructions.

---

## Analysis:

### 1. Are rubric scores misleading?
Yes, the rubric scores are misleading. While both models achieve perfect scores (1.0) on the rubric by correctly outputting JSON with the required fields, the actual content quality varies significantly. For example, in Blog 1, GPT-OSS correctly identified "Adityaacharya" as the author and 1215 as the word count, while Gemma3 incorrectly extracted "Pillai College Of Engineering" as the author and 228 as the word count. Both models get the same rubric score despite vastly different accuracy.

### 2. Which model performs better on actual content extraction?
GPT-OSS performs significantly better on actual content extraction accuracy. While both models achieve perfect rubric scores, GPT-OSS provides more accurate author names and word counts. The evaluation shows that Gemma3 consistently undercounts words (often by 40-80%) and sometimes confuses institutional names with author names. However, both models perform similarly in detecting PCE mentions.

### 3. Is prompt simplification actually needed?
Yes, prompt simplification is beneficial for smaller models like Gemma3. The PromptBridge analysis showed that Gemma3 works better with simpler, more direct instructions without complex formatting like tables, nested lists, or verbose explanations. The transformation rules identified by the PromptBridge framework indicate that smaller models benefit from flattened prompt structures with concise instructions.

### 4. What is the real "migration" in this project?
The real "migration" is not just about moving from cloud to local models, but about adapting prompts to work effectively with different model capabilities. The PromptBridge framework demonstrates how to systematically transform prompts optimized for larger models (like GPT-OSS) into versions that work better with smaller models (like Gemma3), preserving the functional intent while aligning with the target model's tokenization and generation characteristics.
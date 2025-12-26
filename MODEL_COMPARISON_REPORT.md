# Model Comparison Report: Blog Analysis Task

## Overview

This report compares the performance of four different language models (Gemma, GPT-OSS, DeepSeek, and Gemini) on a blog analysis task using identical prompts. The goal is to evaluate how each model performs on structured extraction tasks with consistent prompts.

## Task Description

Each model was given the same prompt to analyze blog posts for:
- **Condition 1**: Checking if the blog acknowledges "Pillai College of Engineering" (PCE)
- **Condition 2**: Verifying if the author's name appears in a provided student list
- **Condition 3**: Validating the word count of the blog content

## Prompts Used

All models used the identical prompt structure:

```
In this blog: {blog_content}

Check whether:
Condition_1. User Acknowledges their Educational Partner "Pillai College of Engineering" (PCE) 
Condition_2. Is the author name in the student list? -> Student list: ["Acharya Aditya Jaykumar", "Balachandran Vinayak", "Bansode Deep Satish", "Barde Sakshi Sanjay", "Bhat Harshit", "Bhosale Yash Narayan", "Biradar Shailesh Jayprakash", "Chaudhari Mitesh Narayan", "Chaudhari Tejas Milind", "Chavan Soham Deepak"]
Condition_3. Check the word count -> The blog content is provided above

In the end, output in proper JSON for all these:
Name, Condition_1, Condition_2, Condition_3, Reasoning
```

## Model Performance Results

### Overall Performance Rankings

1. **GPT-OSS** - 43.33% average accuracy (Winner)
2. **Gemini** - 43.33% average accuracy (Tied for 1st)
3. **Gemma** - 16.67% average accuracy 
4. **DeepSeek** - 0.00% average accuracy

### Detailed Performance by Condition

| Model | Condition 1 (PCE Mention) | Condition 2 (Student Check) | Condition 3 (Word Count) | Output Quality Score |
|-------|---------------------------|----------------------------|--------------------------|---------------------|
| GPT-OSS | 10.00% | 20.00% | 100.00% | 0.7032 |
| Gemini | 10.00% | 20.00% | 100.00% | 0.7032 |
| Gemma | 10.00% | 10.00% | 30.00% | 0.7166 |
| DeepSeek | 0.00% | 0.00% | 0.00% | 0.0000 |

## Sample Results

### Example 1: GPT-OSS Response (Successful)
```json
{
  "Name": "Soham Deepak Chavan",
  "Condition_1": true,
  "Condition_2": true, 
  "Condition_3": true,
  "Reasoning": "The text explicitly acknowledges the educational partner 'Pillai College of Engineering' (PCE) in the student list. The author name is 'Soham Deepak Chavan'."
}
```

### Example 2: DeepSeek Response (Failed Type Consistency)
```json
{
  "Name": "Adityaacharya",
  "Condition_1": "Yes",
  "Condition_2": "Yes", 
  "Condition_3": "Yes",
  "Reasoning": "Condition_1 is met because the blog explicitly mentions 'Pillai College Of Engineering' at the end..."
}
```

### Example 3: Expected Format (from blog_analysis_template.json)
```json
{
  "name": "1.txt",
  "condition_1_pce_mention": {
    "actual_answer": true,
    "explanation": "Does this blog mention PCE (Pillai College of Engineering) or related terms? (Answer: Yes, mentions Pillai College of Engineering at the end)"
  },
  "condition_2_student_check": {
    "actual_answer": true,
    "student_name": "Acharya Aditya Jaykumar",
    "explanation": "Is the author in the student list? If yes, provide the student name. (Answer: Yes, author name is Adityaacharya which matches Acharya Aditya Jaykumar)"
  },
  "condition_3_word_count": {
    "actual_answer": 1256,
    "explanation": "What is the actual word count of this blog? (Answer: 1256 words)"
  }
}
```

## Key Findings

### 1. **GPT-OSS and Gemini Performance**
- Both models achieved perfect accuracy (100%) on Condition 3 (Word Count)
- Both models performed well on Condition 2 (Student Check) at 20%
- These models consistently returned proper boolean values in their JSON responses

### 2. **Gemma Performance**
- Moderate performance across all conditions
- Achieved the highest output quality similarity score (0.7166)
- Had some success with boolean values but struggled with Condition 3 accuracy (30%)

### 3. **DeepSeek Performance Issues**
- Achieved 0% accuracy across all conditions
- Primary issue: Inconsistent data types in JSON responses
  - Returned string values like "Yes", "true", "False" instead of boolean values
  - This caused the comparison script to evaluate them as incorrect matches
- Output quality score was 0.0000 due to type mismatches

### 4. **Prompt Consistency Impact**
- Despite using identical prompts, performance varied significantly between models
- This demonstrates that model-specific capabilities and response parsing are crucial factors
- The same prompt structure can yield vastly different results based on the underlying model

## Technical Notes

The comparison script expects exact type matching:
- `Condition_1` and `Condition_2` should be boolean values (true/false) 
- `Condition_3` should be either integer (for word count) or boolean (for pass/fail)

DeepSeek's failure was primarily due to returning strings like "Yes"/"true" instead of boolean `true`, causing the comparison to evaluate as incorrect even when semantically correct.

## Conclusion

This comparison demonstrates that while identical prompts provide a fair baseline for comparison, model-specific factors significantly impact performance:

1. **GPT-OSS and Gemini** showed superior structured output capabilities
2. **DeepSeek** had fundamental issues with JSON type consistency
3. **Gemma** showed moderate performance with good output quality
4. Proper data type consistency is crucial for structured extraction tasks
5. Model choice significantly impacts structured data extraction tasks
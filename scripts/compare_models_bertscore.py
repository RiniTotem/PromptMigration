import json
import os
import sys
# Add the project root to the Python path so we can import from src if needed
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import warnings
warnings.filterwarnings('ignore')
import bert_score

def calculate_accuracy(generated_results, actual_answers):
    """Calculate accuracy for each condition across all blogs, excluding failed parses."""
    total_blogs = len(actual_answers['blog_analysis_template']['blogs'])
    correct_condition_1 = 0
    correct_condition_2 = 0
    correct_condition_3 = 0
    total_condition_3_diff = 0  # For average difference in word count
    valid_results_count = 0  # Count of non-failed results

    for result in generated_results:
        blog_name = result['Name']
        if blog_name in actual_answers['blog_analysis_template']['blogs']:
            # Check if this is a failed parse
            reasoning = result.get('Reasoning', '')
            if 'Failed to parse model response' in reasoning:
                continue  # Skip failed parses
                
            actual = actual_answers['blog_analysis_template']['blogs'][blog_name]
            valid_results_count += 1
            
            # Check condition 1 (PCE mention) using BERTScore semantic comparison
            actual_c1 = str(actual['condition_1_pce_mention']['actual_answer']).lower()
            result_c1 = str(result.get('Condition_1', '')).lower()
            c1_score = bert_score.score([result_c1], [actual_c1], lang='en', verbose=False)[2][0]
            if c1_score > 0.8:  # Threshold for semantic similarity
                correct_condition_1 += 1
            
            # Check condition 2 (student check) using BERTScore semantic comparison
            actual_c2 = str(actual['condition_2_student_check']['actual_answer']).lower()
            result_c2 = str(result.get('Condition_2', '')).lower()
            c2_score = bert_score.score([result_c2], [actual_c2], lang='en', verbose=False)[2][0]
            if c2_score > 0.8:  # Threshold for semantic similarity
                correct_condition_2 += 1
            
            # Check condition 3 (word count) - allow 5% tolerance
            actual_word_count = actual['condition_3_word_count']['actual_answer']
            generated_word_count = result.get('Condition_3', 0)
            tolerance = actual_word_count * 0.05
            if abs(generated_word_count - actual_word_count) <= tolerance:
                correct_condition_3 += 1
            else:
                total_condition_3_diff += abs(generated_word_count - actual_word_count)

    # Calculate accuracy based only on valid (non-failed) results
    accuracy_1 = correct_condition_1 / valid_results_count if valid_results_count > 0 else 0
    accuracy_2 = correct_condition_2 / valid_results_count if valid_results_count > 0 else 0
    accuracy_3 = correct_condition_3 / valid_results_count if valid_results_count > 0 else 0
    
    avg_word_count_diff = total_condition_3_diff / (valid_results_count - correct_condition_3) if (valid_results_count - correct_condition_3) > 0 and valid_results_count > 0 else 0
    
    return {
        'condition_1_accuracy': accuracy_1,
        'condition_2_accuracy': accuracy_2,
        'condition_3_accuracy': accuracy_3,
        'avg_word_count_diff': avg_word_count_diff,
        'total_blogs': total_blogs,
        'valid_results_count': valid_results_count
    }

def calculate_output_quality_bertscore(generated_results, reference_texts):
    """Calculate output quality using BERTScore for the entire response, excluding failed parses."""
    generated_texts = []
    reference_texts_list = []
    
    for result in generated_results:
        blog_name = result['Name']
        
        if blog_name in reference_texts['blog_analysis_template']['blogs']:
            # Check if this is a failed parse
            reasoning = result.get('Reasoning', '')
            if 'Failed to parse model response' in reasoning:
                continue  # Skip failed parses
                
            actual = reference_texts['blog_analysis_template']['blogs'][blog_name]
            
            # Create text representations for comparison
            generated_text = f"Condition_1: {result.get('Condition_1')}, Condition_2: {result.get('Condition_2')}, Condition_3: {result.get('Condition_3')}, Reasoning: {result.get('Reasoning', '')}"
            
            reference_text = f"Condition_1: {actual['condition_1_pce_mention']['actual_answer']}, Condition_2: {actual['condition_2_student_check']['actual_answer']}, Condition_3: {actual['condition_3_word_count']['actual_answer']}, Reasoning: Actual answers from template"
            
            generated_texts.append(generated_text)
            reference_texts_list.append(reference_text)
    
    if not generated_texts:
        return {'similarity_score': 0.0}
    
    # Calculate BERTScore F1 for the entire response
    P, R, F1 = bert_score.score(generated_texts, reference_texts_list, lang='en', verbose=False)
    avg_f1 = F1.mean().item()
    
    return {
        'similarity_score': avg_f1
    }

def compare_all_models_bertscore(gemma_results_path, gptoss_results_path, deepseek_results_path, gemini_results_path, actual_answers_path):
    """Compare all model results using BERTScore."""
    # Load results
    with open(gemma_results_path, 'r', encoding='utf-8') as f:
        gemma_results = json.load(f)
    
    with open(gptoss_results_path, 'r', encoding='utf-8') as f:
        gptoss_results = json.load(f)
    
    with open(deepseek_results_path, 'r', encoding='utf-8') as f:
        deepseek_results = json.load(f)
    
    with open(gemini_results_path, 'r', encoding='utf-8') as f:
        gemini_results = json.load(f)
    
    with open(actual_answers_path, 'r', encoding='utf-8') as f:
        actual_answers = json.load(f)
    
    print("Comparing all model results using BERTScore...\n")
    
    # Calculate accuracy for all models
    print("Gemma Model Accuracy (using BERTScore semantic matching):")
    gemma_accuracy = calculate_accuracy(gemma_results, actual_answers)
    print(f"  Condition 1 (PCE Mention) Accuracy: {gemma_accuracy['condition_1_accuracy']:.2%}")
    print(f"  Condition 2 (Student Check) Accuracy: {gemma_accuracy['condition_2_accuracy']:.2%}")
    print(f"  Condition 3 (Word Count) Accuracy: {gemma_accuracy['condition_3_accuracy']:.2%}")
    print(f"  Average Word Count Difference: {gemma_accuracy['avg_word_count_diff']:.2f}")
    print()

    print("GPT-OSS Model Accuracy (using BERTScore semantic matching):")
    gptoss_accuracy = calculate_accuracy(gptoss_results, actual_answers)
    print(f"  Condition 1 (PCE Mention) Accuracy: {gptoss_accuracy['condition_1_accuracy']:.2%}")
    print(f"  Condition 2 (Student Check) Accuracy: {gptoss_accuracy['condition_2_accuracy']:.2%}")
    print(f"  Condition 3 (Word Count) Accuracy: {gptoss_accuracy['condition_3_accuracy']:.2%}")
    print(f"  Average Word Count Difference: {gptoss_accuracy['avg_word_count_diff']:.2f}")
    print()

    print("DeepSeek Model Accuracy (using BERTScore semantic matching):")
    deepseek_accuracy = calculate_accuracy(deepseek_results, actual_answers)
    print(f"  Condition 1 (PCE Mention) Accuracy: {deepseek_accuracy['condition_1_accuracy']:.2%}")
    print(f"  Condition 2 (Student Check) Accuracy: {deepseek_accuracy['condition_2_accuracy']:.2%}")
    print(f"  Condition 3 (Word Count) Accuracy: {deepseek_accuracy['condition_3_accuracy']:.2%}")
    print(f"  Average Word Count Difference: {deepseek_accuracy['avg_word_count_diff']:.2f}")
    print()

    print("Gemini Model Accuracy (using BERTScore semantic matching):")
    gemini_accuracy = calculate_accuracy(gemini_results, actual_answers)
    print(f"  Condition 1 (PCE Mention) Accuracy: {gemini_accuracy['condition_1_accuracy']:.2%}")
    print(f"  Condition 2 (Student Check) Accuracy: {gemini_accuracy['condition_2_accuracy']:.2%}")
    print(f"  Condition 3 (Word Count) Accuracy: {gemini_accuracy['condition_3_accuracy']:.2%}")
    print(f"  Average Word Count Difference: {gemini_accuracy['avg_word_count_diff']:.2f}")
    print()

    # Calculate output quality for all models using BERTScore
    print("Gemma Model Output Quality (BERTScore F1):")
    gemma_quality = calculate_output_quality_bertscore(gemma_results, actual_answers)
    print(f"  BERTScore F1: {gemma_quality['similarity_score']:.4f}")
    print()

    print("GPT-OSS Model Output Quality (BERTScore F1):")
    gptoss_quality = calculate_output_quality_bertscore(gptoss_results, actual_answers)
    print(f"  BERTScore F1: {gptoss_quality['similarity_score']:.4f}")
    print()

    print("DeepSeek Model Output Quality (BERTScore F1):")
    deepseek_quality = calculate_output_quality_bertscore(deepseek_results, actual_answers)
    print(f"  BERTScore F1: {deepseek_quality['similarity_score']:.4f}")
    print()

    print("Gemini Model Output Quality (BERTScore F1):")
    gemini_quality = calculate_output_quality_bertscore(gemini_results, actual_answers)
    print(f"  BERTScore F1: {gemini_quality['similarity_score']:.4f}")
    print()

    # Summary comparison
    print("Summary Comparison (using BERTScore semantic matching):")
    print(f"  Gemma - Condition 1: {gemma_accuracy['condition_1_accuracy']:.2%}, Condition 2: {gemma_accuracy['condition_2_accuracy']:.2%}, Condition 3: {gemma_accuracy['condition_3_accuracy']:.2%}, Output Quality: {gemma_quality['similarity_score']:.4f}")
    print(f"  GPT-OSS - Condition 1: {gptoss_accuracy['condition_1_accuracy']:.2%}, Condition 2: {gptoss_accuracy['condition_2_accuracy']:.2%}, Condition 3: {gptoss_accuracy['condition_3_accuracy']:.2%}, Output Quality: {gptoss_quality['similarity_score']:.4f}")
    print(f"  DeepSeek - Condition 1: {deepseek_accuracy['condition_1_accuracy']:.2%}, Condition 2: {deepseek_accuracy['condition_2_accuracy']:.2%}, Condition 3: {deepseek_accuracy['condition_3_accuracy']:.2%}, Output Quality: {deepseek_quality['similarity_score']:.4f}")
    print(f"  Gemini - Condition 1: {gemini_accuracy['condition_1_accuracy']:.2%}, Condition 2: {gemini_accuracy['condition_2_accuracy']:.2%}, Condition 3: {gemini_accuracy['condition_3_accuracy']:.2%}, Output Quality: {gemini_quality['similarity_score']:.4f}")

    # Determine winner for each metric using BERTScore semantic matching
    print("\nWinner for each metric (using BERTScore semantic matching):")
    
    # Condition 1 (PCE Mention)
    c1_scores = {
        'Gemma': gemma_accuracy['condition_1_accuracy'],
        'GPT-OSS': gptoss_accuracy['condition_1_accuracy'],
        'DeepSeek': deepseek_accuracy['condition_1_accuracy'],
        'Gemini': gemini_accuracy['condition_1_accuracy']
    }
    c1_winner = max(c1_scores, key=c1_scores.get)
    print(f"  Condition 1 (PCE Mention): {c1_winner} wins ({c1_scores[c1_winner]:.2%})")
    
    # Condition 2 (Student Check)
    c2_scores = {
        'Gemma': gemma_accuracy['condition_2_accuracy'],
        'GPT-OSS': gptoss_accuracy['condition_2_accuracy'],
        'DeepSeek': deepseek_accuracy['condition_2_accuracy'],
        'Gemini': gemini_accuracy['condition_2_accuracy']
    }
    c2_winner = max(c2_scores, key=c2_scores.get)
    print(f"  Condition 2 (Student Check): {c2_winner} wins ({c2_scores[c2_winner]:.2%})")
    
    # Condition 3 (Word Count)
    c3_scores = {
        'Gemma': gemma_accuracy['condition_3_accuracy'],
        'GPT-OSS': gptoss_accuracy['condition_3_accuracy'],
        'DeepSeek': deepseek_accuracy['condition_3_accuracy'],
        'Gemini': gemini_accuracy['condition_3_accuracy']
    }
    c3_winner = max(c3_scores, key=c3_scores.get)
    print(f"  Condition 3 (Word Count): {c3_winner} wins ({c3_scores[c3_winner]:.2%})")
    
    # Output Quality (BERTScore F1)
    quality_scores = {
        'Gemma': gemma_quality['similarity_score'],
        'GPT-OSS': gptoss_quality['similarity_score'],
        'DeepSeek': deepseek_quality['similarity_score'],
        'Gemini': gemini_quality['similarity_score']
    }
    quality_winner = max(quality_scores, key=quality_scores.get)
    print(f"  Output Quality (BERTScore F1): {quality_winner} wins ({quality_scores[quality_winner]:.4f})")
    
    # Overall winner based on average performance
    avg_scores = {
        'Gemma': (gemma_accuracy['condition_1_accuracy'] + gemma_accuracy['condition_2_accuracy'] + gemma_accuracy['condition_3_accuracy']) / 3,
        'GPT-OSS': (gptoss_accuracy['condition_1_accuracy'] + gptoss_accuracy['condition_2_accuracy'] + gptoss_accuracy['condition_3_accuracy']) / 3,
        'DeepSeek': (deepseek_accuracy['condition_1_accuracy'] + deepseek_accuracy['condition_2_accuracy'] + deepseek_accuracy['condition_3_accuracy']) / 3,
        'Gemini': (gemini_accuracy['condition_1_accuracy'] + gemini_accuracy['condition_2_accuracy'] + gemini_accuracy['condition_3_accuracy']) / 3
    }
    overall_winner = max(avg_scores, key=avg_scores.get)
    print(f"  Overall Performance: {overall_winner} wins ({avg_scores[overall_winner]:.2%} average accuracy)")

def main():
    gemma_results_path = "gemma_blog_analysis_results.json"
    gptoss_results_path = "gptoss_blog_analysis_results.json"
    deepseek_results_path = "deepseek_blog_analysis_results.json"
    gemini_results_path = "gemini_blog_analysis_results.json"
    actual_answers_path = "blog_analysis_template.json"
    
    if not os.path.exists(gemma_results_path):
        print(f"Error: {gemma_results_path} not found. Please run the Gemma analysis script first.")
        return
    
    if not os.path.exists(gptoss_results_path):
        print(f"Error: {gptoss_results_path} not found. Please run the GPT-OSS analysis script first.")
        return
    
    if not os.path.exists(deepseek_results_path):
        print(f"Error: {deepseek_results_path} not found. Please run the DeepSeek analysis script first.")
        return
    
    if not os.path.exists(gemini_results_path):
        print(f"Error: {gemini_results_path} not found. Please run the Gemini analysis script first.")
        return
    
    if not os.path.exists(actual_answers_path):
        print(f"Error: {actual_answers_path} not found. Please ensure the template file exists with actual answers filled in.")
        return
    
    compare_all_models_bertscore(gemma_results_path, gptoss_results_path, deepseek_results_path, gemini_results_path, actual_answers_path)

if __name__ == "__main__":
    main()
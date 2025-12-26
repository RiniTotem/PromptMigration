import json
import os
from collections import defaultdict
import bert_score

def calculate_accuracy(generated_results, actual_answers):
    """Calculate accuracy for each condition across all blogs."""
    total_blogs = len(actual_answers['blog_analysis_template']['blogs'])
    correct_condition_1 = 0
    correct_condition_2 = 0
    correct_condition_3 = 0
    total_condition_3_diff = 0  # For average difference in word count
    
    for result in generated_results:
        blog_name = result['Name']
        if blog_name in actual_answers['blog_analysis_template']['blogs']:
            actual = actual_answers['blog_analysis_template']['blogs'][blog_name]
            
            # Check condition 1 (PCE mention)
            if result.get('Condition_1') == actual['condition_1_pce_mention']['actual_answer']:
                correct_condition_1 += 1
            
            # Check condition 2 (student check)
            if result.get('Condition_2') == actual['condition_2_student_check']['actual_answer']:
                correct_condition_2 += 1
            
            # Check condition 3 (word count) - allow 5% tolerance
            actual_word_count = actual['condition_3_word_count']['actual_answer']
            generated_word_count = result.get('Condition_3', 0)
            tolerance = actual_word_count * 0.05
            if abs(generated_word_count - actual_word_count) <= tolerance:
                correct_condition_3 += 1
            else:
                total_condition_3_diff += abs(generated_word_count - actual_word_count)
    
    accuracy_1 = correct_condition_1 / total_blogs if total_blogs > 0 else 0
    accuracy_2 = correct_condition_2 / total_blogs if total_blogs > 0 else 0
    accuracy_3 = correct_condition_3 / total_blogs if total_blogs > 0 else 0
    
    avg_word_count_diff = total_condition_3_diff / (total_blogs - correct_condition_3) if (total_blogs - correct_condition_3) > 0 else 0
    
    return {
        'condition_1_accuracy': accuracy_1,
        'condition_2_accuracy': accuracy_2,
        'condition_3_accuracy': accuracy_3,
        'avg_word_count_diff': avg_word_count_diff,
        'total_blogs': total_blogs
    }

def calculate_output_quality(generated_results, reference_texts):
    """Calculate output quality using BERTScore."""
    generated_texts = []
    reference_texts_list = []
    
    for result in generated_results:
        blog_name = result['Name']
        generated_text = f"Condition_1: {result.get('Condition_1')}, Condition_2: {result.get('Condition_2')}, Condition_3: {result.get('Condition_3')}, Reasoning: {result.get('Reasoning', '')}"
        
        # For reference text, we'll use the actual answers
        generated_texts.append(generated_text)
        
        # Create a reference text based on actual answers
        if blog_name in reference_texts['blog_analysis_template']['blogs']:
            actual = reference_texts['blog_analysis_template']['blogs'][blog_name]
            reference_text = f"Condition_1: {actual['condition_1_pce_mention']['actual_answer']}, Condition_2: {actual['condition_2_student_check']['actual_answer']}, Condition_3: {actual['condition_3_word_count']['actual_answer']}, Reasoning: Actual answers from template"
            reference_texts_list.append(reference_text)
    
    if not generated_texts or not reference_texts_list:
        return {'precision': 0, 'recall': 0, 'f1': 0}
    
    # Calculate BERTScore
    try:
        p, r, f1 = bert_score.score(
            generated_texts,
            reference_texts_list,
            lang="en",
            verbose=True
        )
        return {
            'precision': p.mean().item(),
            'recall': r.mean().item(),
            'f1': f1.mean().item()
        }
    except Exception as e:
        print(f"Error calculating BERTScore: {e}")
        return {'precision': 0, 'recall': 0, 'f1': 0}

def compare_models(gemma_results_path, gemini_results_path, actual_answers_path):
    """Compare Gemma and Gemini model results."""
    # Load results
    with open(gemma_results_path, 'r', encoding='utf-8') as f:
        gemma_results = json.load(f)
    
    with open(gemini_results_path, 'r', encoding='utf-8') as f:
        gemini_results = json.load(f)
    
    with open(actual_answers_path, 'r', encoding='utf-8') as f:
        actual_answers = json.load(f)
    
    print("Comparing Gemma vs Gemini model results...\n")
    
    # Calculate accuracy for both models
    print("Gemma Model Accuracy:")
    gemma_accuracy = calculate_accuracy(gemma_results, actual_answers)
    print(f"  Condition 1 (PCE Mention) Accuracy: {gemma_accuracy['condition_1_accuracy']:.2%}")
    print(f"  Condition 2 (Student Check) Accuracy: {gemma_accuracy['condition_2_accuracy']:.2%}")
    print(f"  Condition 3 (Word Count) Accuracy: {gemma_accuracy['condition_3_accuracy']:.2%}")
    print(f"  Average Word Count Difference: {gemma_accuracy['avg_word_count_diff']:.2f}")
    print()
    
    print("Gemini Model Accuracy:")
    gemini_accuracy = calculate_accuracy(gemini_results, actual_answers)
    print(f"  Condition 1 (PCE Mention) Accuracy: {gemini_accuracy['condition_1_accuracy']:.2%}")
    print(f"  Condition 2 (Student Check) Accuracy: {gemini_accuracy['condition_2_accuracy']:.2%}")
    print(f"  Condition 3 (Word Count) Accuracy: {gemini_accuracy['condition_3_accuracy']:.2%}")
    print(f"  Average Word Count Difference: {gemini_accuracy['avg_word_count_diff']:.2f}")
    print()
    
    # Calculate output quality for both models
    print("Gemma Model Output Quality (BERTScore):")
    gemma_quality = calculate_output_quality(gemma_results, actual_answers)
    print(f"  Precision: {gemma_quality['precision']:.4f}")
    print(f"  Recall: {gemma_quality['recall']:.4f}")
    print(f"  F1-Score: {gemma_quality['f1']:.4f}")
    print()
    
    print("Gemini Model Output Quality (BERTScore):")
    gemini_quality = calculate_output_quality(gemini_results, actual_answers)
    print(f"  Precision: {gemini_quality['precision']:.4f}")
    print(f"  Recall: {gemini_quality['recall']:.4f}")
    print(f"  F1-Score: {gemini_quality['f1']:.4f}")
    print()
    
    # Summary comparison
    print("Summary Comparison:")
    print(f"  Condition 1 Accuracy - Gemma: {gemma_accuracy['condition_1_accuracy']:.2%}, Gemini: {gemini_accuracy['condition_1_accuracy']:.2%}")
    print(f"  Condition 2 Accuracy - Gemma: {gemma_accuracy['condition_2_accuracy']:.2%}, Gemini: {gemini_accuracy['condition_2_accuracy']:.2%}")
    print(f"  Condition 3 Accuracy - Gemma: {gemma_accuracy['condition_3_accuracy']:.2%}, Gemini: {gemini_accuracy['condition_3_accuracy']:.2%}")
    print(f"  Output Quality F1 - Gemma: {gemma_quality['f1']:.4f}, Gemini: {gemini_quality['f1']:.4f}")
    
    # Determine winner for each metric
    print("\nWinner for each metric:")
    if gemma_accuracy['condition_1_accuracy'] > gemini_accuracy['condition_1_accuracy']:
        print("  Condition 1 (PCE Mention): Gemma wins")
    elif gemma_accuracy['condition_1_accuracy'] < gemini_accuracy['condition_1_accuracy']:
        print("  Condition 1 (PCE Mention): Gemini wins")
    else:
        print("  Condition 1 (PCE Mention): Tie")
        
    if gemma_accuracy['condition_2_accuracy'] > gemini_accuracy['condition_2_accuracy']:
        print("  Condition 2 (Student Check): Gemma wins")
    elif gemma_accuracy['condition_2_accuracy'] < gemini_accuracy['condition_2_accuracy']:
        print("  Condition 2 (Student Check): Gemini wins")
    else:
        print("  Condition 2 (Student Check): Tie")
        
    if gemma_accuracy['condition_3_accuracy'] > gemini_accuracy['condition_3_accuracy']:
        print("  Condition 3 (Word Count): Gemma wins")
    elif gemma_accuracy['condition_3_accuracy'] < gemini_accuracy['condition_3_accuracy']:
        print("  Condition 3 (Word Count): Gemini wins")
    else:
        print("  Condition 3 (Word Count): Tie")
        
    if gemma_quality['f1'] > gemini_quality['f1']:
        print("  Output Quality (F1): Gemma wins")
    elif gemma_quality['f1'] < gemini_quality['f1']:
        print("  Output Quality (F1): Gemini wins")
    else:
        print("  Output Quality (F1): Tie")

def main():
    gemma_results_path = "gemma_blog_analysis_results.json"
    gemini_results_path = "gemini_blog_analysis_results.json"
    actual_answers_path = "blog_analysis_template.json"
    
    if not os.path.exists(gemma_results_path):
        print(f"Error: {gemma_results_path} not found. Please run the Gemma analysis script first.")
        return
    
    if not os.path.exists(gemini_results_path):
        print(f"Error: {gemini_results_path} not found. Please run the Gemini analysis script first.")
        return
    
    if not os.path.exists(actual_answers_path):
        print(f"Error: {actual_answers_path} not found. Please ensure the template file exists with actual answers filled in.")
        return
    
    compare_models(gemma_results_path, gemini_results_path, actual_answers_path)

if __name__ == "__main__":
    main()
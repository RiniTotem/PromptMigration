import os
import json
import re
import sys
# Add the project root to the Python path so we can import from src
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.models.gemini_client import GeminiClient

def get_gemini_blog_analysis(blog_content):
    """Get Gemini's analysis of a blog using the same prompt structure as n8n."""
    
    prompt = f"""In this blog: {blog_content}

Check whether:
Condition_1. User Acknowledges their Educational Partner "Pillai College of Engineering" (PCE) 
Condition_2. Is the author name in the student list? -> Student list: ["Acharya Aditya Jaykumar", "Balachandran Vinayak", "Bansode Deep Satish", "Barde Sakshi Sanjay", "Bhat Harshit", "Bhosale Yash Narayan", "Biradar Shailesh Jayprakash", "Chaudhari Mitesh Narayan", "Chaudhari Tejas Milind", "Chavan Soham Deepak"]
Condition_3. Check the word count -> The blog content is provided above

In the end, output in proper JSON for all these:
Name, Condition_1, Condition_2, Condition_3, Reasoning"""

    # Initialize Gemini client
    client = GeminiClient(api_key="AIzaSyCvgvCa4iro-pFyF733d9_FQREYeAz2S3Y", model_name="gemini-2.5-flash")
    
    try:
        response = client.generate(prompt)
        return response
    except Exception as e:
        print(f"Error calling Gemini: {e}")
        return None

def extract_json_from_response(response_text):
    """Extract JSON from model response."""
    # Look for JSON between curly braces
    start_idx = response_text.find('{')
    end_idx = response_text.rfind('}')
    
    if start_idx != -1 and end_idx != -1:
        json_str = response_text[start_idx:end_idx+1]
        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            print(f"Could not parse JSON from response: {json_str}")
            return None
    return None

def analyze_blog_with_gemini(blog_file_path):
    """Analyze a blog file using Gemini model."""
    with open(blog_file_path, 'r', encoding='utf-8') as file:
        content = file.read()
    
    response = get_gemini_blog_analysis(content)
    
    if response:
        result = extract_json_from_response(response['output'])
        if result:
            return result
    
    # If JSON extraction fails, return a basic response
    return {
        "Name": os.path.basename(blog_file_path),
        "Condition_1": False,
        "Condition_2": False, 
        "Condition_3": len(content.split()),
        "Reasoning": "Failed to parse model response"
    }

def main():
    # Directory containing blog files
    blogs_dir = "Blogs"
    
    # Get all text files in the blogs directory
    blog_files = [f for f in os.listdir(blogs_dir) if f.endswith('.txt')]
    
    results = []
    
    # Analyze each blog file with Gemini
    for blog_file in blog_files:
        file_path = os.path.join(blogs_dir, blog_file)
        try:
            result = analyze_blog_with_gemini(file_path)
            results.append(result)
            print(f"Gemini analysis for {blog_file}:")
            print(f"  PCE Mentioned: {result.get('Condition_1', 'N/A')}")
            print(f"  Author in Student List: {result.get('Condition_2', 'N/A')}")
            print(f"  Word Count: {result.get('Condition_3', 'N/A')}")
            print()
        except Exception as e:
            print(f"Error analyzing {blog_file} with Gemini: {e}")
    
    # Write results to a JSON file
    with open("gemini_blog_analysis_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    
    print("Gemini analysis complete. Results saved to gemini_blog_analysis_results.json")

if __name__ == "__main__":
    main()
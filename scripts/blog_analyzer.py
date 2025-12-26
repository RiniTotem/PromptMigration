import os
import re
import json

def check_pce_mention(content):
    """Check if the content mentions Pillai College of Engineering."""
    pce_patterns = [
        r'PCE',
        r'Pillai\s+College\s+of\s+Engineering', 
        r'Pillai\s+College',
        r'pce\.ac\.in',
        r'Pillai\s+College\s+Of\s+Engineering',  # Case variations
        r'Pillai\s+College\s+Of\s+Engg',
        r'Pillai\s+College',
        r'PCE\s+College',
        r'Pillai\s+Institute'
    ]
    for pattern in pce_patterns:
        if re.search(pattern, content, re.IGNORECASE):
            return True
    return False

def extract_author(content):
    """Extract author name from the content."""
    # Look for author in the first few lines after the title
    lines = content.split('\n')[:15]  # Check first 15 lines
    for i, line in enumerate(lines):
        # Look for common author patterns
        if i > 0 and len(line.strip()) > 0 and not line.strip().isdigit():  # Skip the first title line
            # Skip if it looks like a date or read time
            if not re.search(r'(min read|read|\d{4}|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec|Follow|·)', line, re.IGNORECASE):
                # If line has only one word and next line is similar, it might be author
                if len(line.split()) >= 1:
                    # Check if this looks like a name (contains letters)
                    if re.search(r'[A-Za-z]{2,}', line) and '.com' not in line and 'http' not in line and 'www.' not in line:
                        return line.strip()
    return "Not found"

def check_student_name(author_name, content):
    """Check if the author name is in the student list."""
    # List of students
    students = [
        "Acharya Aditya Jaykumar",
        "Balachandran Vinayak",
        "Bansode Deep Satish",
        "Barde Sakshi Sanjay",
        "Bhat Harshit",
        "Bhosale Yash Narayan",
        "Biradar Shailesh Jayprakash",
        "Chaudhari Mitesh Narayan",
        "Chaudhari Tejas Milind",
        "Chavan Soham Deepak"
    ]
    
    # If we have an author name from the content, check it
    if author_name != "Not found":
        for student in students:
            student_parts = student.lower().split()
            author_parts = author_name.lower().split()
            
            # Check if both first and last names match
            if len(student_parts) >= 2 and len(author_parts) >= 1:
                # Check if any part of the student name matches any part of the author name
                for s_part in student_parts:
                    for a_part in author_parts:
                        if s_part == a_part or s_part in a_part or a_part in s_part:
                            return True, student
        return False, author_name
    
    # If no author name was found in the content, try to find it in the content
    content_lower = content.lower()
    for student in students:
        student_parts = student.lower().split()
        # Check if both the first name and last name appear in the content
        first_name = student_parts[1] if len(student_parts) > 1 else student_parts[0]
        last_name = student_parts[0] if len(student_parts) > 1 else ""
        
        if last_name and first_name in content_lower and last_name in content_lower:
            return True, student
        elif not last_name and first_name in content_lower:
            return True, student
    
    return False, author_name

def count_words(content):
    """Count words in the content."""
    words = content.split()
    return len(words)

def analyze_blog(blog_file_path):
    """Analyze a blog file for the three conditions."""
    with open(blog_file_path, 'r', encoding='utf-8') as file:
        content = file.read()
    
    # Condition 1: Check for PCE mention
    condition_1 = check_pce_mention(content)
    
    # Extract author name
    author_name = extract_author(content)
    
    # Condition 2: Check if author is in student list
    condition_2, matched_student = check_student_name(author_name, content)
    
    # Condition 3: Count words
    condition_3 = count_words(content)
    
    # Prepare reasoning
    reasoning = f"For Condition_1: "
    if condition_1:
        reasoning += "The blog explicitly mentions 'Pillai College of Engineering' or related terms. "
    else:
        reasoning += "The blog does not mention 'Pillai College of Engineering' or related terms. "
    
    reasoning += f"For Condition_2: "
    if condition_2:
        reasoning += f"The author name '{matched_student}' was found in the student list. "
    else:
        reasoning += f"The author name '{author_name}' was not found in the student list. "
    
    reasoning += f"For Condition_3: The blog has {condition_3} words."
    
    return {
        "Name": os.path.basename(blog_file_path),
        "Condition_1": condition_1,
        "Condition_2": condition_2,
        "Condition_3": condition_3,
        "Reasoning": reasoning,
        "Author_Name": matched_student if condition_2 else author_name
    }

def main():
    # Directory containing blog files
    blogs_dir = "Blogs"
    
    # Get all text files in the blogs directory
    blog_files = [f for f in os.listdir(blogs_dir) if f.endswith('.txt')]
    
    results = []
    
    # Analyze each blog file
    for blog_file in blog_files:
        file_path = os.path.join(blogs_dir, blog_file)
        try:
            result = analyze_blog(file_path)
            results.append(result)
            print(f"Analysis for {blog_file}:")
            print(f"  PCE Mentioned: {result['Condition_1']}")
            print(f"  Author in Student List: {result['Condition_2']}")
            print(f"  Word Count: {result['Condition_3']}")
            print(f"  Author Name: {result['Author_Name']}")
            print()
        except Exception as e:
            print(f"Error analyzing {blog_file}: {e}")
    
    # Write results to a JSON file
    with open("blog_analysis_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    
    print("Analysis complete. Results saved to blog_analysis_results.json")

if __name__ == "__main__":
    main()
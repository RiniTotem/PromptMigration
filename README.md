# Prompt Migration System 🚀

A robust, self-learning system for migrating prompts between AI models without quality degradation. Designed for **cost optimization** strategies (e.g., switching from GPT-4 to Llama 3 or Moonshot) while maintaining strict output quality.

## 🌟 Key Features

- **Smart Judge (Correctness-First)**: Uses **Qwen 2.5 32B** with _Chain-of-Thought_ reasoning to independently verify math and logic problems. It catches "confident hallucinations" that standard similarity-based judges miss.
- **Hybrid Refinement Engine**:
  - **Internal Loop**: Automatically analyzes prompt failure points and optimizes instructions using local knowledge.
  - **API-Driven Fallback**: Seamlessly connects to an **External Refinement API** if internal optimization hits a plateau, ensuring maximum prompt quality.
- **Self-Learning Knowledge Base**: Automatically analyzes successful migrations to extract actionable **Prompt Engineering Principles** (e.g., "Use explicit step-by-step instructions"). These insights are stored and injected into future migration runs.
- **Comprehensive Testing Suite**: Built-in validaton across Logic, Coding, Creative Writing, and Data Extraction categories with detailed CSV and Markdown reporting.
- **High-Throughput**: Fully integrated with **Groq** for blazing-fast inference and evaluation.

## 🛠️ Architecture

1. **User Prompt** is processed by the **Prompt Modifier**.
2. **Prompt Modifier** enhances the prompt using **Knowledge Base Insights** and sends it to the **Target Model**.
3. **Smart Judge (Qwen)** evaluates the output against the baseline.
4. **Quality Check**:
   - If quality is **Low**, the system triggers **Internal Refinement** or **External API Refinement** (if stuck) and loops back.
   - If quality is **Good**, the system learns from the success and updates the **Knowledge Base** (`model_knowledge_base.json`).

## 📦 Prerequisites

- Python 3.10+
- A **Groq** API Key

## 🚀 Setup

1.  **Clone the repository**:

    ```bash
    git clone https://github.com/RiniTotem/PromptMigration.git
    cd PromptMigration
    ```

2.  **Install dependencies**:

    ```bash
    pip install groq python-dotenv requests
    ```

3.  **Configure Environment**:
    Create a `.env` file in the root directory:
    ```ini
    GROQ_API_KEY=your_groq_api_key_here
    ```

## 💻 Usage

### 1. Run the Main Migration Engine (Basic)

To migrate a specific prompt (default: "Green Ball" logic puzzle) using the standard internal loop:

```bash
python main.py
```

### 2. Run API-Driven Migration (Advanced)

To use the new API-driven refinement capabilities (recommended for complex prompts):

```bash
python api_migration.py
```

_This script attempts internal optimization first, but triggers an external API call if quality standards are not met._

### 3. Run the Comprehensive Test Suite

To validate the system across multiple scenarios (Math, Logic, Creative Writing, Coding) and generate detailed reports:

```bash
python comprehensive_test.py
```

**Outputs:**

- `comprehensive_test_report.md`: A summary markdown report of pass rates and quality scores.
- `test_prompt_migration_log.csv`: A detailed CSV log of every prompt attempt and result.

## 📂 Project Structure

- `main.py`: **Core Engine**. Contains the migration loop, model definitions, and judge logic.
- `api_migration.py`: **API Extension**. Advanced migration script that connects to external refinement APIs.
- `comprehensive_test.py`: **Test Suite**. Runs extensive tests across categories and generates reports.
- `prompt_knowledge_base.py`: **The Brain**. Logic to analyze prompt differences and extract insights.
- `model_knowledge_base.json`: **Memory**. Stores learned best practices for each model.
- `test_workflow_prompts.py`: **Basic Verification**. Older simple test script.

## 🧠 Knowledge Base

The system acts as a "Prompt Engineer that remembers." Check `model_knowledge_base.json` to see what it has learned.
Example of learned insight:

> "Use explicit step-by-step reasoning instructions to prevent logic errors in multi-step subtraction tasks."

---

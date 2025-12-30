# Prompt Migration System 🚀

A robust, self-learning system for migrating prompts between AI models without quality degradation. Designed for **cost optimization** strategies (e.g., switching from GPT-4 to Llama 3 or Moonshot) while maintaining strict output quality.

## 🌟 Key Features

- **Smart Judge (Correctness-First)**: Uses **Qwen 2.5 32B** with _Chain-of-Thought_ reasoning to independently verify math and logic problems. It catches "confident hallucinations" that standard similarity-based judges miss.
- **Self-Learning Knowledge Base**: Automatically analyzes successful migrations to extract actionable **Prompt Engineering Principles** (e.g., "Use explicit step-by-step instructions"). These insights are stored and injected into future migration runs.
- **Cross-Architecture Optimization**: Validated support for migrating prompts between different model families (e.g., Llama → Moonshot/Mistral).
- **High-Throughput**: Fully integrated with **Groq** for blazing-fast inference and evaluation.

## 🛠️ Architecture

```mermaid
graph LR
    User[User Prompt] --> Optimizer[Prompt Modifier]
    Optimizer -->|Optimized Prompt + KB Insights| Shifted[Target Model (Cheap)]
    Shifted --> Judge[Smart Judge (Qwen)]
    Judge -->|Quality Score < Base| Optimizer
    Judge -->|Quality Score >= Base| Knowledge[Knowledge Base]
    Knowledge -->|Store Learned Principles| JSON[model_knowledge_base.json]
```

## 📦 Prerequisites

- Python 3.10+
- A **Groq** API Key

## 🚀 Setup

1.  **Clone the repository**:

    ```bash
    git clone <your-repo-url>
    cd <your-repo-dir>
    ```

2.  **Install dependencies**:

    ```bash
    pip install groq python-dotenv
    ```

3.  **Configure Environment**:
    Create a `.env` file in the root directory:
    ```ini
    GROQ_API_KEY=your_groq_api_key_here
    ```

## 💻 Usage

### 1. Run the Main Migration Engine

To migrate a specific prompt (default: "Green Ball" logic puzzle):

```bash
python main.py
```

_Modify `main.py`'s `if __name__ == "__main__":` block to change the prompt or target model._

### 2. Run the Test Suite

To validate the system across multiple scenarios (Math, Logic, Creative Writing, Coding):

```bash
python test_workflow_prompts.py
```

_This will run 4-5 test cases, verify correctness, and populate the Knowledge Base._

## 📂 Project Structure

- `main.py`: **Core Engine**. Contains the migration loop, model definitions, and judge logic.
- `prompt_knowledge_base.py`: **The Brain**. Contains logic to analyze prompt differences using LLMs and extract high-level prompting insights.
- `model_knowledge_base.json`: **Memory**. Stores learned best practices for each model.
- `test_workflow_prompts.py`: **Verification**. Automated test suite.

## 🧠 Knowledge Base

The system acts as a "Prompt Engineer that remembers." Check `model_knowledge_base.json` to see what it has learned.
Example of learned insight:

> "Use explicit step-by-step reasoning instructions to prevent logic errors in multi-step subtraction tasks."

---

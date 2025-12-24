# src/engine/migration_engine.py
import json
from dataclasses import dataclass, asdict
from typing import List, Dict, Callable, Optional
from ..models.base import BaseModelClient


@dataclass
class EvalExample:
    """Single evaluation example."""
    id: str
    input_text: str
    ground_truth: Optional[str] = None


@dataclass
class EvalResult:
    """Result of evaluating a single example."""
    example_id: str
    source_model: str
    target_model: str
    source_output: str
    target_output: str
    source_latency_ms: float
    target_latency_ms: float
    text_similarity: float
    source_score: float
    target_score: float


def jaccard_similarity(a: str, b: str) -> float:
    """
    Calculate Jaccard similarity between two strings.
    
    Args:
        a: First string
        b: Second string
        
    Returns:
        Jaccard similarity score (0.0 to 1.0)
    """
    wa = set(a.lower().split())
    wb = set(b.lower().split())
    if not wa or not wb:
        return 0.0
    return len(wa & wb) / len(wa | wb)


class PromptMigrationEngine:
    """
    Engine for migrating and evaluating prompts across different models.
    """
    
    def __init__(
        self,
        source_client: BaseModelClient,
        target_client: BaseModelClient,
        source_prompt_template: str,
        target_prompt_template: str,
        rubric: Optional[Dict[str, Callable[[str], float]]] = None,
    ):
        """
        Initialize the migration engine.
        
        Args:
            source_client: Client for the source model (e.g., Gemini)
            target_client: Client for the target model (e.g., local Ollama)
            source_prompt_template: Template for source prompts with {input} placeholder
            target_prompt_template: Template for target prompts with {input} placeholder
            rubric: Dictionary of evaluation functions (name -> function)
        """
        self.source_client = source_client
        self.target_client = target_client
        self.source_tpl = source_prompt_template
        self.target_tpl = target_prompt_template
        self.rubric = rubric or {}

    def _fill(self, tpl: str, example: EvalExample) -> str:
        """Fill template with example data."""
        return tpl.format(input=example.input_text)

    def _rubric_score(self, text: str) -> float:
        """
        Calculate average rubric score for generated text.
        
        Args:
            text: Generated text to evaluate
            
        Returns:
            Average score across all rubric functions
        """
        if not self.rubric:
            return 0.0
        scores = [fn(text) for fn in self.rubric.values()]
        return sum(scores) / len(scores)

    def run_example(self, ex: EvalExample) -> EvalResult:
        """
        Run evaluation on a single example.
        
        Args:
            ex: Evaluation example
            
        Returns:
            Evaluation result with outputs, latencies, and scores
        """
        # Fill prompts
        s_prompt = self._fill(self.source_tpl, ex)
        t_prompt = self._fill(self.target_tpl, ex)

        # Generate from source model
        s_resp = self.source_client.generate(s_prompt)
        
        # Generate from target model
        t_resp = self.target_client.generate(t_prompt)

        # Calculate metrics
        sim = jaccard_similarity(s_resp["output"], t_resp["output"])
        s_score = self._rubric_score(s_resp["output"])
        t_score = self._rubric_score(t_resp["output"])

        return EvalResult(
            example_id=ex.id,
            source_model=self.source_client.name,
            target_model=self.target_client.name,
            source_output=s_resp["output"],
            target_output=t_resp["output"],
            source_latency_ms=s_resp["latency_ms"],
            target_latency_ms=t_resp["latency_ms"],
            text_similarity=sim,
            source_score=s_score,
            target_score=t_score,
        )

    def run_batch(self, examples: List[EvalExample]) -> List[EvalResult]:
        """
        Run evaluation on a batch of examples.
        
        Args:
            examples: List of evaluation examples
            
        Returns:
            List of evaluation results
        """
        return [self.run_example(ex) for ex in examples]

    @staticmethod
    def save_jsonl(results: List[EvalResult], path: str) -> None:
        """
        Save results to JSONL file.
        
        Args:
            results: List of evaluation results
            path: Output file path
        """
        with open(path, "w", encoding="utf-8") as f:
            for r in results:
                f.write(json.dumps(asdict(r), ensure_ascii=False) + "\n")

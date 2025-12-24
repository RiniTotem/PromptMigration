# src/engine/evaluation.py
"""
Evaluation rubric for QA/content-audit tasks.
"""

import json
import re
from typing import Dict, Callable


def json_like(answer: str) -> float:
    """
    Check if the answer contains JSON-like structure.
    
    Args:
        answer: Generated text to check
        
    Returns:
        1.0 if JSON-like structure detected, 0.0 otherwise
    """
    return 1.0 if "{" in answer and "}" in answer else 0.0


def mentions_author_key(answer: str) -> float:
    """
    Check if the answer mentions an author field.
    
    Args:
        answer: Generated text to check
        
    Returns:
        1.0 if author field mentioned, 0.0 otherwise
    """
    return 1.0 if "author" in answer.lower() else 0.0


def valid_word_count_field(answer: str) -> float:
    """
    Check if the answer contains a word_count field.
    
    Args:
        answer: Generated text to check
        
    Returns:
        1.0 if word_count field present, 0.0 otherwise
    """
    return 1.0 if "word_count" in answer.lower() else 0.0


def mentions_pce_field(answer: str) -> float:
    """
    Check if the answer contains a mentions_pce field.
    
    Args:
        answer: Generated text to check
        
    Returns:
        1.0 if mentions_pce field present, 0.0 otherwise
    """
    return 1.0 if "mentions_pce" in answer.lower() or "pce" in answer.lower() else 0.0


# Default rubric for QA/content-audit workflow
RUBRIC: Dict[str, Callable[[str], float]] = {
    "json": json_like,
    "author_field": mentions_author_key,
    "word_count_field": valid_word_count_field,
    "pce_field": mentions_pce_field,
}

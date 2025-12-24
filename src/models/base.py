# src/models/base.py
from abc import ABC, abstractmethod
from typing import Dict, Any


class BaseModelClient(ABC):
    """Base interface for all model clients."""
    name: str

    @abstractmethod
    def generate(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """
        Generate a response from the model.
        
        Args:
            prompt: The input prompt text
            **kwargs: Additional provider-specific parameters
            
        Returns:
            Dictionary with at least:
            {
                "output": str,           # Generated text
                "latency_ms": float,     # Generation time in milliseconds
                "raw": Any               # Provider-specific response object
            }
        """
        ...

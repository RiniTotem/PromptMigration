# src/models/ollama_client.py
import time
import requests
from typing import Dict, Any
from .base import BaseModelClient


class OllamaClient(BaseModelClient):
    """Client for local Ollama models."""
    
    def __init__(self, model_name: str = "llama3.2:1b", base_url: str = "http://localhost:11434"):
        """
        Initialize Ollama client.
        
        Args:
            model_name: Name of the Ollama model (e.g., 'llama3.2:1b', 'qwen2:0.5b', 'phi3:mini')
            base_url: Base URL for Ollama API (default: http://localhost:11434)
        """
        self.name = model_name
        self.base_url = base_url.rstrip("/")

    def generate(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """
        Generate text using local Ollama model.
        
        Args:
            prompt: Input prompt text
            **kwargs: Additional Ollama-specific parameters
            
        Returns:
            Dictionary with output, latency_ms, and raw response
        """
        t0 = time.time()
        payload = {
            "model": self.name,
            "prompt": prompt,
            "stream": False,
        }
        # Merge any additional kwargs into payload
        payload.update(kwargs)
        
        resp = requests.post(
            f"{self.base_url}/api/generate",
            json=payload,
            timeout=600
        )
        t1 = time.time()
        resp.raise_for_status()
        data = resp.json()
        text = data.get("response", "")
        return {
            "output": text,
            "latency_ms": (t1 - t0) * 1000,
            "raw": data,
        }

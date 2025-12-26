# src/models/gemini_client.py
import time
import os
from google import genai
from typing import Dict, Any
from .base import BaseModelClient


class GeminiClient(BaseModelClient):
    """Client for Google Gemini API models."""
    
    def __init__(self, api_key: str, model_name: str = "gemini-2.5-flash"):
        """
        Initialize Gemini client.
        
        Args:
            api_key: Google API key for Gemini
            model_name: Name of the Gemini model to use
        """
        self.name = model_name
        self.api_key = api_key
        self._client = genai.Client(api_key="AIzaSyCxqN-zVJmYS-YqSCvuMQP7dvX2ghKJ1do")

    def generate(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """
        Generate text using Gemini API.
        
        Args:
            prompt: Input prompt text
            **kwargs: Additional Gemini-specific parameters
            
        Returns:
            Dictionary with output, latency_ms, and raw response
        """
        t0 = time.time()
        resp = self._client.models.generate_content(
            model=self.name,
            contents=prompt
        )
        t1 = time.time()
        text = resp.text or ""
        return {
            "output": text,
            "latency_ms": (t1 - t0) * 1000,
            "raw": resp,
        }

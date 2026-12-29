"""Factory for instantiating the configured LLM provider."""

from __future__ import annotations

from core.config import AppConfig
from llm.base import LLMProvider
from llm.gemini_provider import GeminiProvider
from llm.ollama_provider import OllamaProvider


def create_provider(config: AppConfig) -> LLMProvider:
    """Create the active LLMProvider based on AppConfig."""
    provider = config.llm_provider.strip().lower()
    if provider == "ollama":
        return OllamaProvider(host=config.ollama_host, model_name=config.ollama_model)
    if provider == "gemini":
        return GeminiProvider(api_key=config.gemini_api_key, model_name=config.gemini_model)
    raise ValueError(f"Unsupported LLM provider: {config.llm_provider!r}. Use 'gemini' or 'ollama'.")

"""Local Ollama provider; the graph owns retry policy."""
from __future__ import annotations
from langchain_core.language_models.chat_models import BaseChatModel
from src.config import AppConfig


def create_llm(config: AppConfig) -> BaseChatModel:
    from langchain_ollama import ChatOllama
    return ChatOllama(
        model=config.model,
        base_url=config.base_url,
        temperature=0,
        num_ctx=config.num_ctx,
        num_predict=512,
        client_kwargs={"timeout": config.llm_timeout_seconds, "trust_env": False},
    )

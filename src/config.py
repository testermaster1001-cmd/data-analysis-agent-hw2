"""Validated local-only HW3 baseline configuration."""
from __future__ import annotations
from dataclasses import dataclass
import os
from dotenv import load_dotenv

LOCAL_URLS = {"http://127.0.0.1:11434", "http://localhost:11434", "http://host.containers.internal:11434"}

@dataclass(frozen=True)
class AppConfig:
    provider: str = "ollama"
    model: str = "qwen3:4b-instruct-2507-q4_K_M"
    base_url: str = "http://127.0.0.1:11434"
    num_ctx: int = 4096
    max_tool_calls: int = 8
    llm_timeout_seconds: float = 90.0
    llm_max_retries: int = 0
    llm_retry_base_seconds: float = 1.5

    def __post_init__(self):
        if self.provider != "ollama" or self.model not in {"qwen3:4b", "qwen3:4b-instruct-2507-q4_K_M"}:
            raise ValueError("HW3 僅允許指定的 Ollama 本機模型。")
        if self.base_url not in LOCAL_URLS:
            raise ValueError("OLLAMA_BASE_URL 必須是 localhost、127.0.0.1 或 host.containers.internal 的 11434 HTTP 端點。")
        if not 1024 <= self.num_ctx <= 32768:
            raise ValueError("OLLAMA_NUM_CTX 必須介於 1024～32768。")
        if not 1 <= self.max_tool_calls <= 20:
            raise ValueError("MAX_TOOL_CALLS 必須介於 1～20。")
        if not 5 <= self.llm_timeout_seconds <= 600:
            raise ValueError("LLM_TIMEOUT_SECONDS 必須介於 5～600 秒。")
        if not 0 <= self.llm_max_retries <= 4:
            raise ValueError("LLM_MAX_RETRIES 必須介於 0～4。")
        if not 0 <= self.llm_retry_base_seconds <= 10:
            raise ValueError("LLM_RETRY_BASE_SECONDS 必須介於 0～10。")

    @classmethod
    def from_env(cls) -> "AppConfig":
        load_dotenv()
        try:
            return cls(
                provider=os.getenv("LLM_PROVIDER", "ollama").strip().lower(),
                model=os.getenv("LLM_MODEL", "qwen3:4b-instruct-2507-q4_K_M").strip(),
                base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").strip().rstrip("/"),
                num_ctx=int(os.getenv("OLLAMA_NUM_CTX", "4096")),
                max_tool_calls=int(os.getenv("MAX_TOOL_CALLS", "8")),
                llm_timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", "90")),
                llm_max_retries=int(os.getenv("LLM_MAX_RETRIES", "0")),
                llm_retry_base_seconds=float(os.getenv("LLM_RETRY_BASE_SECONDS", "1.5")),
            )
        except ValueError:
            raise

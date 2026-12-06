import pytest
from src.config import AppConfig

@pytest.mark.parametrize("provider,model,url", [
    ("openai", "qwen3:4b", "http://127.0.0.1:11434"),
    ("ollama", "qwen3:cloud", "http://127.0.0.1:11434"),
    ("ollama", "qwen3:4b", "https://ollama.com"),
])
def test_reject_nonlocal_configuration(provider, model, url):
    with pytest.raises(ValueError):
        AppConfig(provider=provider, model=model, base_url=url)


def test_local_config_needs_no_api_key(monkeypatch):
    for k in ("OPENAI_API_KEY", "GOOGLE_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("LLM_PROVIDER", "ollama")
    monkeypatch.setenv("LLM_MODEL", "qwen3:4b")
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    assert AppConfig.from_env().provider == "ollama"


def test_qwen_text_cleanup():
    pytest.importorskip("langgraph")
    from src.agent.graph import _as_text
    assert _as_text("reasoning text</think>答案") == "答案"
    assert _as_text("<think>reasoning text</think>答案") == "答案"
    assert _as_text("<think>unfinished") == ""
    assert _as_text("答案") == "答案"

from pathlib import Path

from sciagent.config import Settings


def test_settings_defaults():
    settings = Settings(_env_file=None)
    assert settings.deepseek_base_url == "https://api.deepseek.com"
    assert settings.deepseek_model == "deepseek-chat"
    assert settings.deepseek_api_key is None
    assert settings.request_timeout_s == 60.0
    assert settings.data_dir == Path("data")


def test_settings_env_override(monkeypatch):
    monkeypatch.setenv("SCIAGENT_DEEPSEEK_API_KEY", "test-key")
    monkeypatch.setenv("SCIAGENT_DEEPSEEK_MODEL", "deepseek-test")
    settings = Settings(_env_file=None)
    assert settings.deepseek_api_key == "test-key"
    assert settings.deepseek_model == "deepseek-test"

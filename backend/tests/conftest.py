"""Tes tidak boleh terpengaruh file .env di laptop (API key, PIN, key Gemini)."""
import pytest

VARIABEL = ("HR_API_KEY", "GEMINI_API_KEY", "GEMINI_MODEL", "PENELITI_PIN", "HR_DATABASE", "VERCEL")


@pytest.fixture(autouse=True)
def tanpa_env_laptop(monkeypatch):
    monkeypatch.setattr("dotenv.load_dotenv", lambda *a, **k: None)
    for v in VARIABEL:
        monkeypatch.delenv(v, raising=False)

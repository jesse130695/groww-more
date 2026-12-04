"""Tests run offline by default: no Groq calls, so they are fast, repeatable and never use the
free per-minute limit. Live checks are run on purpose (see docs/phase6_generation_report.md)."""
import pytest

from app import answer, generation
from config import settings


@pytest.fixture(autouse=True)
def offline_llm(monkeypatch):
    monkeypatch.setattr(settings, "GROQ_API_KEY", "")
    monkeypatch.setattr(generation, "_client", None)
    answer._CACHE.clear()
    yield
    answer._CACHE.clear()

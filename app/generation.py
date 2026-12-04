"""Answer generation with Groq (main: openai/gpt-oss-20b, backup: openai/gpt-oss-120b; see config/settings.py).

generate(question, chunks) -> {"answer": str, "chunk": "C1".."C4"} or None if the LLM is unavailable.
The model only chooses words and which chunk it used; the app attaches the link and date.
"""
from __future__ import annotations

import json
import time

from config import prompts, settings

_client = None


def _get_client():
    global _client
    if _client is None and settings.GROQ_API_KEY:
        from groq import Groq
        _client = Groq(api_key=settings.GROQ_API_KEY, timeout=20, max_retries=0)
    return _client


def build_context(chunks: list[dict]) -> str:
    parts = []
    for i, c in enumerate(chunks, 1):
        parts.append(f"[C{i}] {c['scheme']} — {c['doc_type']} dated {c['doc_date']} — section: {c['section']}\n{c['text']}")
    return "\n\n".join(parts)


def build_messages(question: str, chunks: list[dict]) -> list[dict]:
    return [
        {"role": "system", "content": prompts.SYSTEM_PROMPT},
        {"role": "user", "content": prompts.USER_TEMPLATE.format(question=question, context=build_context(chunks))},
    ]


class Busy(Exception):
    """Rate-limited after retries."""


def generate(question: str, chunks: list[dict], llm=None) -> dict | None:
    """llm: optional callable(messages) -> str, used by tests. Returns None if no LLM is configured/reachable."""
    messages = build_messages(question, chunks)
    if llm is not None:
        raw = llm(messages)
    else:
        client = _get_client()
        if client is None:
            return None
        raw = None
        # main → backup immediately on a rate limit (each has its own free limit); wait only if both are busy
        attempts = [(settings.LLM_MODEL, 0), (settings.LLM_BACKUP_MODEL, 0), (settings.LLM_MODEL, 2), (settings.LLM_BACKUP_MODEL, 0)]
        for model, wait in attempts:
            if wait:
                time.sleep(wait)
            try:
                resp = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=settings.LLM_TEMPERATURE,
                    max_tokens=settings.LLM_MAX_TOKENS,
                    response_format={"type": "json_object"},
                    **({"reasoning_effort": "low"} if "gpt-oss" in model else {}),
                )
                raw = resp.choices[0].message.content
                break
            except Exception as e:  # noqa: BLE001
                if getattr(e, "status_code", None) == 429:
                    continue
                if model == settings.LLM_BACKUP_MODEL:
                    return None  # both failed for a non-rate-limit reason → template fallback
        if raw is None:
            raise Busy()
    try:
        out = json.loads(raw)
        return {"answer": str(out.get("answer", "")).strip(), "chunk": str(out.get("chunk", "")).strip(), "raw": raw}
    except (json.JSONDecodeError, AttributeError):
        return {"answer": "", "chunk": "", "raw": raw}

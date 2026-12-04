"""Validation of LLM answers + extractive template fallback.

validate(answer, chunk) -> (ok, reasons, cleaned_answer)
template_answer(question, topics, chunks) -> (answer, chunk) built only from document text.
"""
from __future__ import annotations

import re

from config import settings
from pipeline.p2_chunking import TOPIC_RE

ADVICE_WORDS = re.compile(
    r"\b(you should|i recommend|we recommend|recommended|is a good (choice|investment)|better (fund|choice|option)|"
    r"best (fund|choice|option)|worth investing|consider investing|ideal for you|suitable for you)\b",
    re.I,
)
RETURN_WORDS = re.compile(r"\b(returns?|returned|returning|cagr|xirr|performance|performed|gained|yielded)\b", re.I)
# A return CLAIM = return wording next to a figure ("returned 12%", "CAGR of 14.2%"), or CAGR/XIRR at all.
# Plain mentions ("seeks to track the returns of the Nifty 50") are allowed: they are the scheme's stated objective.
RETURN_CLAIM = re.compile(
    r"\b(cagr|xirr|annuali[sz]ed\s+returns?)\b"
    r"|\b(returns?|returned|gained|yielded|delivered|performance|grew)\b\W+(?:\w+\W+){0,6}?[-+]?\d+(?:\.\d+)?\s?%"
    r"|[-+]?\d+(?:\.\d+)?\s?%\W+(?:\w+\W+){0,4}?(returns?|gain|growth|cagr)\b",
    re.I,
)
BENCHMARK_NAME = re.compile(r"total\s+returns?\s+index|\btri\b", re.I)
NUMBER = re.compile(r"(?:₹\s?)?\d[\d,]*(?:\.\d+)?\s?%?")
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z₹(\"'])")


def _norm_num(s: str) -> str:
    return s.replace("₹", "").replace(",", "").replace(" ", "").rstrip("%").rstrip(".")


def numbers_in(text: str) -> set[str]:
    out = set()
    for m in NUMBER.findall(text):
        n = _norm_num(m)
        if n:
            out.add(n)
            if "." in n:
                out.add(n.rstrip("0").rstrip("."))
    return out


def sentences(text: str) -> list[str]:
    return [s.strip() for s in SENTENCE_SPLIT.split(text.strip()) if s.strip()]


def validate(answer: str, chunk_text: str) -> tuple[bool, list[str], str]:
    reasons = []
    if not answer or answer.upper().startswith("NOT_FOUND"):
        return False, ["not found"], ""
    sents = sentences(answer)
    if len(sents) > settings.MAX_SENTENCES:
        answer = " ".join(sents[: settings.MAX_SENTENCES])
        reasons.append("trimmed to 3 sentences")
    source_nums = numbers_in(chunk_text)
    bad = [n for n in numbers_in(answer) if n not in source_nums]
    if bad:
        return False, reasons + [f"numbers not in source: {bad}"], answer
    if ADVICE_WORDS.search(answer):
        return False, reasons + ["advice wording"], answer
    if RETURN_CLAIM.search(BENCHMARK_NAME.sub("", answer)):  # a return figure; "Total Returns Index" is a benchmark name
        return False, reasons + ["return wording"], answer
    return True, reasons, answer


def template_answer(question: str, topics: list[str], chunks: list[dict]) -> tuple[str, dict] | None:
    """Extractive fallback: the 1–2 document sentences that best match the question's topic."""
    q_words = {w for w in re.findall(r"[a-z]{3,}", question.lower())}
    best = None
    for c in chunks:
        text = re.sub(r"\s+", " ", c["text"])
        # table rows read "Scheme | Field | Value": keep the value part readable
        text = text.replace(" | ", ": ", 1).replace(" | ", " — ")
        for s in sentences(text) or [text]:
            if len(s) < 25 or len(s) > 650:  # exit-load schedules are long single sentences
                continue
            score = sum(2 for t in topics if TOPIC_RE[t].search(s)) + len(q_words & set(re.findall(r"[a-z]{3,}", s.lower()))) / 5
            if re.search(r"\d+(\.\d+)?\s?%|₹\s?\d|\bnil\b|\b\d+\s+(days?|months?|years?)\b", s, re.I):  # states the figure
                score += 1.5
            if re.search(r"\billustrat|\bsay,|\bfor example\b|\bscenario", s, re.I):
                continue
            if RETURN_CLAIM.search(BENCHMARK_NAME.sub("", s)) or ADVICE_WORDS.search(s):
                continue
            if best is None or score > best[0]:
                best = (score, s, c)
    if not best or best[0] < 1:
        return None
    s = best[1]
    if not s.endswith((".", "!", "?")):
        s += "."
    return s, best[2]

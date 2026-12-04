"""Suggested questions and typeahead.

Only fields the facts table can answer are suggested, so a suggestion never leads to "not found".
Typeahead is keyword matching (no LLM call): instant and free.
"""
from __future__ import annotations

import re

from app import facts

TEMPLATES = {
    "exit_load": "What is the exit load of {s}?",
    "min_sip": "What is the minimum SIP amount for {s}?",
    "min_lumpsum": "What is the minimum lump-sum investment for {s}?",
    "lock_in": "What is the lock-in period of {s}?",
    "riskometer": "What is the riskometer level of {s}?",
    "benchmark": "What is the benchmark of {s}?",
    "expense_ratio": "What is the expense ratio of {s}?",
    "category": "Which category is {s} in?",
}
KEYWORDS = {
    "exit_load": ["exit", "load", "redeem", "redemption", "withdraw", "charge", "penalty"],
    "min_sip": ["sip", "minimum", "monthly", "min"],
    "min_lumpsum": ["lump", "lumpsum", "minimum", "one time", "invest"],
    "lock_in": ["lock", "lockin", "3 years", "elss", "tax"],
    "riskometer": ["risk", "riskometer", "safe"],
    "benchmark": ["benchmark", "index", "tri"],
    "expense_ratio": ["expense", "ter", "fee", "cost", "ratio"],
    "category": ["category", "type", "kind"],
}
GENERAL = [
    ("How do I download my capital-gains statement?", ["capital", "gain", "tax", "statement", "itr"]),
    ("How do I get my Consolidated Account Statement (CAS)?", ["cas", "statement", "account", "holdings"]),
    ("What is an index fund?", ["index", "what is"]),
    ("What is a liquid fund?", ["liquid", "what is"]),
]
PRIORITY = ["exit_load", "min_sip", "lock_in", "riskometer", "benchmark", "expense_ratio", "min_lumpsum", "category"]


FIELD_TOPICS = {"exit_load": {"exit_load"}, "min_sip": {"sip", "min_investment"}, "min_lumpsum": {"min_investment"},
                "lock_in": {"lock_in"}, "riskometer": {"riskometer"}, "benchmark": {"benchmark"},
                "expense_ratio": {"expense_ratio"}, "category": {"category"}}


def for_scheme(scheme: str, n: int = 4, exclude_topics: set | None = None) -> list[str]:
    out = []
    for f in PRIORITY:
        if exclude_topics and FIELD_TOPICS[f] & exclude_topics:
            continue
        r = facts.get(scheme, f)
        if r and r["value"] and not (f == "lock_in" and r["value"].startswith("None")):
            out.append(TEMPLATES[f].format(s=scheme))
        if len(out) >= n:
            break
    return out


def typeahead(text: str, scheme: str | None = None, n: int = 6) -> list[str]:
    q = text.lower().strip()
    if len(q) < 2:
        return for_scheme(scheme) if scheme else [g[0] for g in GENERAL[:3]]
    words = set(re.findall(r"[a-z0-9]+", q))
    scored = []
    targets = [scheme] if scheme else facts.schemes()
    for s in targets:
        s_hit = any(w in s.lower() for w in words if len(w) > 2) or bool(scheme)
        for f, kws in KEYWORDS.items():
            r = facts.get(s, f)
            if not r or not r["value"] or (f == "lock_in" and r["value"].startswith("None")):
                continue
            k = sum(1 for kw in kws if kw in q or any(w.startswith(kw[:4]) or (len(w) >= 3 and kw.startswith(w)) for w in words if len(w) >= 3))
            if k and s_hit:
                scored.append((k + (2 if scheme else 1), TEMPLATES[f].format(s=s)))
    for g, kws in GENERAL:
        k = sum(1 for kw in kws if kw in q)
        if k:
            scored.append((k, g))
    seen, out = set(), []
    for _, s in sorted(scored, key=lambda x: -x[0]):
        if s not in seen:
            seen.add(s); out.append(s)
    return out[:n]

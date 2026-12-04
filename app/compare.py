"""Compare tab: two schemes side by side on factual, non-performance fields.

No returns, no ranking, no "better". Each row carries its own source and date.
"""
from __future__ import annotations

from app import facts

COMPARE_FIELDS = ["category", "benchmark", "riskometer", "expense_ratio", "exit_load", "min_sip", "min_lumpsum", "lock_in", "aum"]


def compare(a: str, b: str) -> dict:
    if a not in facts.schemes() or b not in facts.schemes():
        raise ValueError("Unknown scheme")
    rows = []
    for f in COMPARE_FIELDS:
        ra, rb = facts.get(a, f), facts.get(b, f)
        va, vb = ra["value"], rb["value"]
        rows.append({
            "field": f,
            "label": ra["label"],
            "a": {"value": va, "source_url": ra["url"] or ra["fallback_url"], "date": facts.nice_date(ra["doc_date"]),
                  "source_type": ra["source_type"], "missing": va is None},
            "b": {"value": vb, "source_url": rb["url"] or rb["fallback_url"], "date": facts.nice_date(rb["doc_date"]),
                  "source_type": rb["source_type"], "missing": vb is None},
            "differs": (va or "").strip().lower() != (vb or "").strip().lower(),
        })
    return {
        "a": a, "b": b, "rows": rows,
        "note": "Facts from official documents, each with its own date. Expense ratio is for the Direct plan. "
                "Returns are not compared; see each fund's factsheet.",
    }

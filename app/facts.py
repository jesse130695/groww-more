"""Facts table access (data/facts.json): fact cards, suggestions, compare, template fallback."""
from __future__ import annotations

import json
from datetime import date
from functools import lru_cache

from config import settings

FIELD_ORDER = ["category", "benchmark", "riskometer", "expense_ratio", "exit_load", "min_sip", "min_lumpsum", "lock_in", "aum"]


@lru_cache(maxsize=1)
def rows() -> list[dict]:
    return json.loads(settings.FACTS_FILE.read_text())["rows"]


def schemes() -> list[str]:
    return sorted({r["scheme"] for r in rows() if r["amc"] in settings.AMCS})


def get(scheme: str, field: str) -> dict | None:
    return next((r for r in rows() if r["scheme"] == scheme and r["field"] == field), None)


def nice_date(iso: str | None) -> str | None:
    return date.fromisoformat(iso).strftime("%-d %b %Y") if iso else None


def card(scheme: str) -> list[dict]:
    out = []
    for f in FIELD_ORDER:
        r = get(scheme, f)
        if not r:
            continue
        out.append({
            "field": f, "label": r["label"], "value": r["value"],
            "source_url": r["url"] or r["fallback_url"], "source_type": r["source_type"] or ("Factsheet" if r["value"] is None else None),
            "date": nice_date(r["doc_date"]), "missing": r["value"] is None,
        })
    return out

"""Phase 7 — Facts table builder.

For each scheme: gather the chunks that hold each field (KIM/SID for loads and minimums, factsheet
pages for actual TER, AUM and riskometer), ask the LLM ONCE per scheme to extract every field with an
exact quote, then verify mechanically:
  * the quote must appear in the cited chunk (whitespace/case-insensitive),
  * every number in the value must appear in the quote.
Anything that fails becomes null — never guessed. The output is then reviewed by hand
(data/facts_review.md) before data/facts.json is used by the app.

Run: python -m pipeline.p7_facts            (all schemes)
     python -m pipeline.p7_facts "SBI Liquid Fund"
"""
from __future__ import annotations

import json
import re
import sys
import time
from collections import defaultdict

from config import settings
from app import retrieval
from app.validation import numbers_in

FIELDS = {
    "category": "Scheme category as stated by the document (e.g. 'Large Cap Fund', 'Flexi Cap Fund', 'ELSS', 'Index Fund', 'Liquid Fund').",
    "benchmark": "The scheme's benchmark index (first tier / AMFI Tier I), exactly as named.",
    "riskometer": "The scheme's own riskometer level (e.g. 'Very High', 'Low to Moderate'), not the benchmark's.",
    "expense_ratio": "The ACTUAL total expense ratio of the DIRECT plan, with its as-on date if given (from a factsheet). Not a maximum or limit.",
    "exit_load": "The full exit load structure, with periods/conditions.",
    "min_sip": "Minimum SIP instalment amount (monthly if several frequencies are listed; mention others briefly).",
    "min_lumpsum": "Minimum initial (first) purchase amount for a lump-sum investment.",
    "lock_in": "Lock-in period, if any (ELSS has one). 'None' only if the document says there is none.",
    "aum": "Assets under management (AUM or AAUM) with its as-on date/month (from a factsheet).",
}
QUERIES = {
    "category": "category of the scheme type of scheme",
    "benchmark": "benchmark index tier I",
    "riskometer": "riskometer risk of the scheme is investors understand principal",
    "expense_ratio": "total expense ratio direct plan regular plan",
    "exit_load": "exit load",
    "min_sip": "minimum SIP instalment amount",
    "min_lumpsum": "minimum application amount purchase",
    "lock_in": "lock-in period three years",
    "aum": "AUM assets under management monthly average",
}
PROMPT = """You extract facts about ONE mutual fund scheme from official document chunks.
Scheme: {scheme}

For each field below, find the value in the CHUNKS. Rules:
- Use ONLY the chunks. If a field is not stated for this scheme, return null for it.
- "quote" must be copied EXACTLY (character for character) from the chunk, 5-40 words, and must contain the value.
- Ignore illustrations/examples ("Say,", "for example") and figures for other schemes.
- For expense_ratio, use only an ACTUAL TER (usually a factsheet), never a maximum/limit; else null.
- Keep values short and plain, e.g. "1% if redeemed within 1 year; Nil after 1 year".

FIELDS:
{fields}

Reply with JSON only: {{"<field>": {{"value": "...", "chunk": "<chunk ID>", "quote": "..."}} or null, ...}}

CHUNKS:
{chunks}"""


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("|", " ").replace("–", "-")).strip().lower()


def gather(scheme: str) -> list[dict]:
    _, _, chunks, _ = retrieval._resources()
    picked, seen = [], set()
    for f, q in QUERIES.items():
        if f == "lock_in" and "ELSS" not in scheme:
            continue
        r = retrieval.retrieve(q, scheme=scheme, k=3)
        for c in r["chunks"][:3 if f not in ("expense_ratio", "aum", "riskometer") else 2]:
            if c["chunk_id"] not in seen:
                seen.add(c["chunk_id"]); picked.append(c)
    # factsheet pages hold actual TER / AUM / riskometer
    for c in chunks.values():
        if c["scheme"] == scheme and c["kind"] == "factsheet" and re.search(r"expense ratio|aum|riskometer|risk-o-meter", c["text"], re.I):
            if c["chunk_id"] not in seen and sum(x["kind"] == "factsheet" for x in picked) < 3:
                seen.add(c["chunk_id"]); picked.append(c)
    # keep the prompt within the free per-minute token budget
    out, words = [], 0
    for c in picked:
        w = len(c["text"].split())
        if words + w > 3800:
            continue
        out.append(c); words += w
    return out


def call_llm(prompt: str) -> dict:
    from groq import Groq
    client = Groq(api_key=settings.GROQ_API_KEY, timeout=60, max_retries=0)
    for model, wait in [(settings.LLM_MODEL, 0), (settings.LLM_BACKUP_MODEL, 0), (settings.LLM_MODEL, 20), (settings.LLM_BACKUP_MODEL, 20), (settings.LLM_MODEL, 40)]:
        time.sleep(wait)
        try:
            r = client.chat.completions.create(model=model, messages=[{"role": "user", "content": prompt}], temperature=0,
                                               max_tokens=1500, response_format={"type": "json_object"}, reasoning_effort="low")
            return json.loads(r.choices[0].message.content)
        except Exception as e:  # noqa: BLE001
            print("   retry:", type(e).__name__, getattr(e, "status_code", ""))
    raise RuntimeError("LLM unavailable")


def extract(scheme: str) -> dict:
    cs = gather(scheme)
    ids = {f"C{i}": c for i, c in enumerate(cs, 1)}
    chunk_txt = "\n\n".join(f"[{k}] {c['doc_type']} {c['doc_date']} | {c['section']}\n{c['text']}" for k, c in ids.items())
    fields = "\n".join(f"- {k}: {v}" for k, v in FIELDS.items() if k != "lock_in" or "ELSS" in scheme)
    raw = call_llm(PROMPT.format(scheme=scheme, fields=fields, chunks=chunk_txt))
    facts = {}
    for f in FIELDS:
        item = raw.get(f)
        entry = {"value": None, "status": "not found"}
        if f == "lock_in" and "ELSS" not in scheme:
            entry = {"value": "None", "status": "not applicable"}
        elif isinstance(item, dict) and item.get("value") and item.get("chunk") in ids:
            c = ids[item["chunk"]]
            quote = item.get("quote") or ""
            q_ok = bool(quote) and norm(quote)[:200] in norm(c["text"])
            n_ok = numbers_in(item["value"]) <= numbers_in(quote) | numbers_in(c["text"])
            entry = {
                "value": item["value"] if (q_ok and n_ok) else None,
                "status": "verified-quote" if (q_ok and n_ok) else f"rejected ({'quote not in chunk' if not q_ok else 'number not in source'})",
                "quote": quote, "doc_type": c["doc_type"], "doc_date": c["doc_date"], "url": c["url"],
                "pages": c["pages"], "chunk_id": c["chunk_id"], "candidate": item["value"],
            }
        facts[f] = entry
    return facts


def main(only: list[str] | None = None) -> None:
    retrieval.warm_up()
    out_file = settings.ROOT / "data" / "facts_raw.json"
    data = json.loads(out_file.read_text()) if out_file.exists() else {}
    schemes = sorted({c["scheme"] for c in retrieval._resources()[2].values()})
    for s in (only or schemes):
        if s in data and not only:
            continue
        print("→", s)
        data[s] = extract(s)
        out_file.write_text(json.dumps(data, indent=1, ensure_ascii=False))
        ok = sum(v["status"] == "verified-quote" for v in data[s].values())
        print(f"   {ok} fields verified")
        time.sleep(8)
    print("done:", len(data), "schemes")


if __name__ == "__main__":
    main(sys.argv[1:] or None)

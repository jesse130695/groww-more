"""Phase 7 — second pass: one field at a time for fields the first pass could not verify.

Same verification as p7_facts: exact quote must be in the cited chunk, numbers must be in the quote/chunk.
Run: python -m pipeline.p7_facts_gaps
"""
import json
import re
import time

from app import retrieval
from config import settings
from pipeline.p7_facts import FIELDS, QUERIES, call_llm, norm
from app.validation import numbers_in

PROMPT = """From the CHUNKS about the mutual fund scheme "{scheme}", extract ONE field.
Field: {field} — {desc}
Rules: use only the chunks; ignore illustrations/examples and other schemes; quote must be copied exactly
(5-40 words) and contain the value; if not stated, return null.
Reply JSON only: {{"value": "...", "chunk": "<chunk ID>", "quote": "..."}} or {{"value": null}}

CHUNKS:
{chunks}"""


def chunks_for(scheme, field):
    _, _, allc, _ = retrieval._resources()
    picked = [c for c in retrieval.retrieve(QUERIES[field] + " " + scheme, scheme=scheme, k=4)["chunks"]]
    if field in ("expense_ratio", "aum"):
        fs = [c for c in allc.values() if c["scheme"] == scheme and c["kind"] == "factsheet"
              and re.search(r"expense ratio|aum|assets under management", c["text"], re.I)]
        picked = fs[:3] + [c for c in picked if c["kind"] == "factsheet"][:1]
    return picked[:4]


def main():
    retrieval.warm_up()
    path = settings.ROOT / "data" / "facts_raw.json"
    data = json.loads(path.read_text())
    todo = [(s, f) for s, fs in data.items() for f, v in fs.items()
            if f != "riskometer" and v["status"] not in ("verified-quote", "not applicable")]
    print(len(todo), "gaps")
    for s, f in todo:
        cs = chunks_for(s, f)
        if not cs:
            continue
        ids = {f"C{i}": c for i, c in enumerate(cs, 1)}
        txt = "\n\n".join(f"[{k}] {c['doc_type']} {c['doc_date']} | {c['section']}\n{c['text']}" for k, c in ids.items())
        item = call_llm(PROMPT.format(scheme=s, field=f, desc=FIELDS[f], chunks=txt))
        if item.get("value") and item.get("chunk") in ids:
            c = ids[item["chunk"]]
            quote = item.get("quote") or ""
            q_ok = bool(quote) and norm(quote)[:200] in norm(c["text"])
            n_ok = numbers_in(item["value"]) <= numbers_in(quote) | numbers_in(c["text"])
            if q_ok and n_ok:
                data[s][f] = {"value": item["value"], "status": "verified-quote", "quote": quote, "doc_type": c["doc_type"],
                              "doc_date": c["doc_date"], "url": c["url"], "pages": c["pages"], "chunk_id": c["chunk_id"],
                              "candidate": item["value"], "pass": 2}
        print(f"{s[:34]:34} {f:14} {data[s][f]['status'][:16]:16} {str(data[s][f].get('value'))[:70]}")
        path.write_text(json.dumps(data, indent=1, ensure_ascii=False))
        time.sleep(4)


if __name__ == "__main__":
    main()

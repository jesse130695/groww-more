"""RAG stage 1 — Loading.

Reads every PDF listed in config/corpus.yaml, extracts text and tables page by page,
cleans them, attaches metadata, and writes one JSON line per page to pages.jsonl.

Run: python -m pipeline.p1_loading
"""
from __future__ import annotations

import json
import re
import time
from collections import Counter
from multiprocessing import Pool

import pdfplumber
import yaml
from pypdf import PdfReader

from config import settings

# Boilerplate that appears in almost every MF document and carries no facts.
BOILERPLATE = [
    re.compile(r"mutual fund investments are subject to market risks,?\s*read all scheme related documents carefully\.?", re.I),
]
PAGE_NUMBER = re.compile(r"^\s*(page\s*)?\d{1,3}(\s*(of|/)\s*\d{1,3})?\s*$", re.I)
NORMALISE = [
    ("ﬁ", "fi"), ("ﬂ", "fl"), ("–", "-"), ("—", "-"), ("’", "'"),
    ("‘", "'"), ("“", '"'), ("”", '"'), (" ", " "), ("•", "-"),
]


def normalise(text: str) -> str:
    for a, b in NORMALISE:
        text = text.replace(a, b)
    text = re.sub(r"\bRs\.?\s*(?=\d)", "₹", text)
    text = re.sub(r"[ \t]+", " ", text)
    return text


def extract_pages(path: str) -> list[dict]:
    """Return raw text + tables per page; pypdf fallback for pages pdfplumber cannot read."""
    pages = []
    fallback = None
    with pdfplumber.open(path) as pdf:
        for i, page in enumerate(pdf.pages, start=1):
            rec = {"page": i, "text": "", "tables": [], "error": None}
            try:
                rec["text"] = page.extract_text() or ""
                for t in page.extract_tables() or []:
                    rows = [[normalise((c or "").replace("\n", " ")).strip() for c in row] for row in t]
                    rows = [r for r in rows if any(r)]
                    if rows:
                        rec["tables"].append(rows)
            except Exception as e:  # noqa: BLE001
                try:
                    fallback = fallback or PdfReader(path)
                    rec["text"] = fallback.pages[i - 1].extract_text() or ""
                    rec["error"] = f"pdfplumber failed, pypdf used: {type(e).__name__}"
                except Exception as e2:  # noqa: BLE001
                    rec["error"] = f"page failed: {type(e2).__name__}"
            pages.append(rec)
    return pages


def clean_pages(pages: list[dict]) -> list[dict]:
    """Remove repeated headers/footers, page numbers and boilerplate."""
    n = len(pages)
    repeated = set()
    if n >= 4:
        counts = Counter()
        for p in pages:
            for line in {l.strip() for l in p["text"].splitlines() if l.strip()}:
                counts[line] += 1
        repeated = {line for line, c in counts.items() if c > n * 0.5 and len(line) < 200}
    for p in pages:
        lines = []
        for line in p["text"].splitlines():
            s = line.strip()
            if not s or s in repeated or PAGE_NUMBER.match(s):
                continue
            lines.append(s)
        text = normalise("\n".join(lines))
        for pat in BOILERPLATE:
            text = pat.sub("", text)
        p["text"] = re.sub(r"\n{3,}", "\n\n", text).strip()
        p["removed_repeated_lines"] = len(repeated)
    return pages


def load_document(doc: dict) -> tuple[dict, list[dict], dict]:
    t0 = time.time()
    path = str(settings.ROOT / doc["file"])
    pages = clean_pages(extract_pages(path))
    meta = {k: doc[k] for k in ("amc", "scheme", "category", "doc_type", "doc_date", "url")}
    records = [{"doc_id": doc["id"], **meta, "page": p["page"], "text": p["text"], "tables": p["tables"]} for p in pages]
    report = {
        "doc_id": doc["id"],
        "pages": len(pages),
        "failed_pages": [p["page"] for p in pages if p["error"] and p["error"].startswith("page failed")],
        "fallback_pages": [p["page"] for p in pages if p["error"] and "pypdf used" in p["error"]],
        "empty_pages": [p["page"] for p in pages if not p["text"]],
        "tables": sum(len(p["tables"]) for p in pages),
        "chars": sum(len(p["text"]) for p in pages),
        "repeated_lines_removed": pages[0]["removed_repeated_lines"] if pages else 0,
        "seconds": round(time.time() - t0, 1),
    }
    return doc, records, report


def main() -> None:
    docs = yaml.safe_load(settings.CORPUS_FILE.read_text())
    docs = [d for d in docs if d["amc"] in settings.AMCS]
    settings.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    settings.LOG_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    with Pool() as pool:
        results = pool.map(load_document, docs)
    reports = []
    with open(settings.PAGES_FILE, "w", encoding="utf-8") as f:
        for _, records, report in results:
            for r in records:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
            reports.append(report)
    summary = {
        "documents": len(reports),
        "pages": sum(r["pages"] for r in reports),
        "failed_pages": sum(len(r["failed_pages"]) for r in reports),
        "fallback_pages": sum(len(r["fallback_pages"]) for r in reports),
        "empty_pages": sum(len(r["empty_pages"]) for r in reports),
        "tables": sum(r["tables"] for r in reports),
        "chars": sum(r["chars"] for r in reports),
        "seconds": round(time.time() - t0, 1),
    }
    (settings.PROCESSED_DIR / "load_report.json").write_text(json.dumps({"summary": summary, "documents": reports}, indent=2))
    with open(settings.LOG_DIR / "phase1.log", "a") as log:
        log.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} phase1 {json.dumps(summary)}\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

"""RAG stage 2 — Chunking.

Strategy: section-based chunking.
  * KIM / SID text is grouped under the documents' own headings, so a fact is not cut in half.
  * Long sections are split at sentence boundaries (~400 words, ~50-word overlap).
  * KIM / SID tables become their own chunks, one row rendered as "Scheme | Field | Value"
    (tables extract more cleanly than plain text, see Phase 1 findings).
  * Factsheets cover every scheme of an AMC: only pages about our 15 schemes are kept,
    each tagged with its scheme.
  * Every chunk gets topic tags (exit_load, lock_in, ...) from synonym patterns, because
    documents word the same fact differently (e.g. HDFC never says "lock-in").

Run: python -m pipeline.p2_chunking
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from collections import Counter, defaultdict

import yaml

from config import settings

# ---------------------------------------------------------------- topic tags
TOPICS = {
    "exit_load": r"exit\s*load|load\s*structure|redeemed\s+or\s+switched\s+out\s+within",
    "lock_in": r"lock[\s-]?in|until\s+completion\s+of\s+(three|3)\s+years|cannot\s+be\s+(assigned|redeemed)",
    "min_investment": r"minimum\s+(application|investment|amount|purchase|subscription|sip|installment|instalment)|min\.?\s+(sip|investment|application)|and\s+(in\s+)?multiples?\s+of|any\s+amount\s+thereafter",
    "sip": r"\bsip\b|systematic\s+investment",
    "benchmark": r"benchmark|\btri\b|total\s+return(s)?\s+index",
    "riskometer": r"risk[\s-]?o[\s-]?meter|risk\s+of\s+the\s+scheme\s+is|principal\s+will\s+be\s+at|potential\s+risk\s+class",
    "expense_ratio": r"expense\s+ratio|\bter\b|recurring\s+expenses|base\s+expense",
    "fund_manager": r"fund\s+manager|managing\s+the\s+scheme\s+since",
    "plans_options": r"plans?\s+and\s+options?|direct\s+plan|regular\s+plan|idcw|growth\s+option",
    "objective": r"investment\s+objective",
    "asset_allocation": r"asset\s+allocation",
    "aum": r"\baum\b|assets\s+under\s+management|monthly\s+average",
    "statements": r"account\s+statement|consolidated\s+account\s+statement|\bcas\b|capital\s+gain",
    "tax": r"80c|income[\s-]?tax|capital\s+gains?\s+tax|stt",
    "redemption": r"redemption|repurchase|switch[\s-]?out",
    "category": r"category\s+of\s+the\s+scheme|scheme\s+type|type\s+of\s+scheme|an\s+open[\s-]ended",
}
TOPIC_RE = {k: re.compile(v, re.I) for k, v in TOPICS.items()}

# ---------------------------------------------------------------- headings
KNOWN_HEADINGS = re.compile(
    r"^(investment objective|asset allocation|benchmark|load structure|exit load|entry load|"
    r"minimum (application|investment|amount|redemption)[^.]{0,40}|plans? and options?|"
    r"name of the fund manager|fund manager|risk ?o ?meter|riskometer|recurring expenses|"
    r"total expense ratio|lock[\s-]?in|dividend policy|idcw policy|scheme specific risk factors|"
    r"tax treatment[^.]{0,40}|applicable nav[^.]{0,40}|despatch of redemption[^.]{0,40}|"
    r"scheme performance|scheme characteristics|portfolio|statement[s]? of account|"
    r"account statements?|consolidated account statement[^.]{0,20})\s*:?\s*$",
    re.I,
)
NUMBERED = re.compile(r"^(?:[IVXL]{1,5}|\d{1,2}(?:\.\d{1,2})*|[A-H])[\.\)]\s+[A-Z][^.]{2,80}$")


def is_heading(line: str) -> bool:
    s = line.strip()
    if not 3 <= len(s) <= 90 or s.endswith((",", ";")):
        return False
    # portfolio / holdings lines ("SHRIRAM FINANCE LTD. 1.32%") are not headings
    if "%" in s or re.search(r"\b(LTD|LIMITED|INC)\b\.?", s) or re.search(r"\d[\d,.]*\s*$", s):
        return False
    if KNOWN_HEADINGS.match(s) or NUMBERED.match(s):
        return True
    letters = [c for c in s if c.isalpha()]
    return len(letters) >= 4 and sum(c.isupper() for c in letters) / len(letters) > 0.85 and len(s.split()) <= 10


# ---------------------------------------------------------------- helpers
def words(t: str) -> int:
    return len(t.split())


def slug(s: str) -> str:
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", s.lower())).strip("-")[:40] or "section"


def tags_for(text: str) -> list[str]:
    return [k for k, rx in TOPIC_RE.items() if rx.search(text)]


SENT = re.compile(r"(?<=[.;:])\s+(?=[A-Z(•\-])")


def split_long(text: str, max_w=settings.CHUNK_WORDS, overlap=settings.CHUNK_OVERLAP) -> list[str]:
    """Split at sentence boundaries into ~max_w-word pieces with ~overlap words carried over."""
    if words(text) <= max_w:
        return [text]
    sents = [s for s in SENT.split(text.replace("\n", " ")) if s.strip()]
    out, cur = [], []
    for s in sents:
        sw = s.split()
        while len(sw) > max_w:  # a single run-on "sentence" (common in tables flattened to text)
            if cur:
                out.append(" ".join(cur))
                cur = cur[-overlap:]
            take = max_w - len(cur)
            cur += sw[:take]
            sw = sw[take:]
            out.append(" ".join(cur))
            cur = cur[-overlap:]
        if len(cur) + len(sw) > max_w and cur:
            out.append(" ".join(cur))
            cur = cur[-overlap:]
        cur += sw
    if cur and (not out or words(" ".join(cur)) > overlap):
        out.append(" ".join(cur))
    return out


# ---------------------------------------------------------------- KIM / SID
def text_sections(pages: list[dict]) -> list[dict]:
    """Group lines under headings across page breaks."""
    sections, cur = [], {"heading": "Introduction", "lines": [], "pages": []}
    for p in pages:
        for line in p["text"].splitlines():
            if is_heading(line):
                if words(" ".join(cur["lines"])) >= 15:
                    sections.append(cur)
                    cur = {"heading": line.strip().rstrip(":"), "lines": [], "pages": []}
                else:  # tiny section: fold its heading into the next one
                    cur["heading"] = line.strip().rstrip(":")
                    cur["lines"] = cur["lines"]
            cur["lines"].append(line)
            if p["page"] not in cur["pages"]:
                cur["pages"].append(p["page"])
    if cur["lines"]:
        sections.append(cur)
    return sections


def table_rows(pages: list[dict], scheme: str) -> list[dict]:
    """Each table row with a label and a value → 'Scheme | Field | Value'. Short rows are grouped."""
    out = []
    for p in pages:
        for t in p["tables"]:
            buf, buf_label = [], None
            for row in t:
                cells = [c for c in row if c]
                if len(cells) < 2:
                    continue
                label, value = cells[0], " ; ".join(cells[1:])
                line = f"{scheme} | {label} | {value}"
                buf.append(line)
                buf_label = buf_label or label
                if words(" ".join(buf)) >= 25:
                    out.append({"heading": buf_label[:80], "text": "\n".join(buf), "pages": [p["page"]]})
                    buf, buf_label = [], None
            if buf:
                out.append({"heading": (buf_label or "Table")[:80], "text": "\n".join(buf), "pages": [p["page"]]})
    return out


# ---------------------------------------------------------------- factsheets
def scheme_aliases(scheme: str) -> list[str]:
    base = scheme.replace(" - ", " ").replace("–", " ")
    alts = {base, scheme}
    alts.add(base.replace("Flexi Cap", "Flexicap"))
    alts.add(base.replace("Flexicap", "Flexi Cap"))
    alts.add(base.replace("ELSS Tax Saver", "ELSS - Tax Saver"))
    return [re.sub(r"\s+", r"\\s*[-–]?\\s*", re.escape(a).replace("\\ ", " ")) for a in alts]


def factsheet_pages(pages: list[dict], schemes: list[str]) -> dict[str, list[dict]]:
    """A page belongs to a scheme if the scheme's name appears near the top of the page."""
    pats = {s: re.compile("|".join(scheme_aliases(s)), re.I) for s in schemes}
    found = defaultdict(list)
    for p in pages:
        head = p["text"][:400]
        hits = [s for s, rx in pats.items() if rx.search(head)]
        if len(hits) == 1:  # index or comparison pages name many schemes; skip those
            found[hits[0]].append(p)
    return found


# ---------------------------------------------------------------- main
def make_chunk(doc_meta, scheme, heading, text, pages, kind, counter):
    sid = f"{doc_meta['doc_id']}::{slug(heading)}"
    counter[sid] += 1
    return {
        "chunk_id": f"{sid}::{counter[sid] - 1}",
        "doc_id": doc_meta["doc_id"],
        "amc": doc_meta["amc"],
        "scheme": scheme,
        "category": doc_meta["category"],
        "doc_type": doc_meta["doc_type"],
        "doc_date": doc_meta["doc_date"],
        "url": doc_meta["url"],
        "section": heading,
        "pages": sorted(set(pages)),
        "kind": kind,  # text | table | factsheet
        "topics": tags_for(heading + " " + text),
        "words": words(text),
        "text": text.strip(),
    }


def main() -> None:
    t0 = time.time()
    docs = {d["id"]: d for d in yaml.safe_load(settings.CORPUS_FILE.read_text()) if d["amc"] in settings.AMCS}
    by_doc = defaultdict(list)
    for line in open(settings.PAGES_FILE, encoding="utf-8"):
        p = json.loads(line)
        if p["doc_id"] in docs:
            by_doc[p["doc_id"]].append(p)

    schemes_by_amc = defaultdict(set)
    for d in docs.values():
        if d["scheme"] != "ALL":
            schemes_by_amc[d["amc"]].add(d["scheme"])
    scheme_category = {d["scheme"]: d["category"] for d in docs.values() if d["scheme"] != "ALL"}

    chunks, seen = [], set()
    counter = Counter()
    report = {}

    def add(c):
        h = hashlib.md5(c["text"].lower().encode()).hexdigest()
        if c["words"] < 5 or h in seen:
            return
        seen.add(h)
        chunks.append(c)

    for doc_id, pages in by_doc.items():
        d = docs[doc_id]
        meta = {"doc_id": doc_id, **{k: d[k] for k in ("amc", "category", "doc_type", "doc_date", "url")}}
        before = len(chunks)
        if d["doc_type"] == "Factsheet":
            for scheme, sp in factsheet_pages(pages, sorted(schemes_by_amc[d["amc"]])).items():
                m = {**meta, "category": scheme_category[scheme]}
                for p in sp:
                    for piece in split_long(p["text"]):
                        add(make_chunk(m, scheme, f"Factsheet page {p['page']}", piece, [p["page"]], "factsheet", counter))
        else:
            for sec in text_sections(pages):
                body = "\n".join(sec["lines"])
                for piece in split_long(body):
                    add(make_chunk(meta, d["scheme"], sec["heading"], piece, sec["pages"], "text", counter))
            for row in table_rows(pages, d["scheme"]):
                for i, piece in enumerate(split_long(row["text"])):
                    if i:  # continuation of a long row keeps its "Scheme | Field |" context
                        piece = f"{d['scheme']} | {row['heading']} (contd.) | {piece}"
                    add(make_chunk(meta, d["scheme"], row["heading"], piece, row["pages"], "table", counter))
        mine = chunks[before:]
        report[doc_id] = {
            "chunks": len(mine),
            "text": sum(c["kind"] == "text" for c in mine),
            "table": sum(c["kind"] == "table" for c in mine),
            "factsheet": sum(c["kind"] == "factsheet" for c in mine),
            "avg_words": round(sum(c["words"] for c in mine) / max(1, len(mine))),
            "sections": len({c["section"] for c in mine}),
        }

    with open(settings.CHUNKS_FILE, "w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    # coverage: which topics each scheme has
    coverage = defaultdict(Counter)
    for c in chunks:
        for t in c["topics"]:
            coverage[c["scheme"]][t] += 1
    summary = {
        "chunks": len(chunks),
        "avg_words": round(sum(c["words"] for c in chunks) / len(chunks)),
        "max_words": max(c["words"] for c in chunks),
        "by_kind": dict(Counter(c["kind"] for c in chunks)),
        "seconds": round(time.time() - t0, 1),
    }
    (settings.PROCESSED_DIR / "chunk_report.json").write_text(json.dumps(
        {"summary": summary, "documents": report, "coverage": {s: dict(v) for s, v in coverage.items()}}, indent=2))
    with open(settings.LOG_DIR / "phase2.log", "a") as log:
        log.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} phase2 {json.dumps(summary)}\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

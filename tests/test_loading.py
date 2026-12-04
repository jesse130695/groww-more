"""Phase 1 checks: every document loaded, cleaned, with metadata."""
import json
import re
from collections import Counter, defaultdict

import yaml

from config import settings

PAGES = [json.loads(l) for l in open(settings.PAGES_FILE, encoding="utf-8")]
DOCS = yaml.safe_load(settings.CORPUS_FILE.read_text())
BY_DOC = defaultdict(list)
for p in PAGES:
    BY_DOC[p["doc_id"]].append(p)


def test_all_documents_loaded():
    assert set(BY_DOC) == {d["id"] for d in DOCS}


def test_no_failed_pages():
    report = json.loads((settings.PROCESSED_DIR / "load_report.json").read_text())
    assert report["summary"]["failed_pages"] == 0


def test_metadata_present():
    for p in PAGES:
        for k in ("amc", "scheme", "doc_type", "doc_date", "url", "page"):
            assert p[k], (p["doc_id"], k)


def test_no_repeated_headers_or_boilerplate():
    for doc, ps in BY_DOC.items():
        if len(ps) >= 4:
            counts = Counter(l for p in ps for l in set(p["text"].splitlines()))
            assert all(n <= len(ps) * 0.5 for n in counts.values()), doc
    assert not any("subject to market risks, read all" in p["text"].lower() for p in PAGES)


def test_key_facts_survive_loading():
    """Spot facts that later phases must find."""
    def has(doc, pattern):
        return any(re.search(pattern, p["text"] + json.dumps(p["tables"]), re.I) for p in BY_DOC[doc])
    assert has("sbi-flexicap-fund-kim", r"exit load")
    # HDFC's ELSS KIM never says "lock-in"; it says units cannot be redeemed until three years.
    assert has("hdfc-elss-tax-saver-fund-kim", r"until\s+completion\s+of\s+three\s+years")
    assert has("icici-prudential-liquid-fund-sid", r"exit load")
    assert has("hdfc-nifty-50-index-fund-kim", r"benchmark")

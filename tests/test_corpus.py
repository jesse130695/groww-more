"""Phase 0 checks: corpus registry is complete and consistent."""
import yaml

from config import settings

DOCS = yaml.safe_load(settings.CORPUS_FILE.read_text())
SCHEMES = {d["scheme"] for d in DOCS if d["scheme"] != "ALL"}


def test_document_count():
    assert len(DOCS) == 32


def test_files_exist():
    for d in DOCS:
        assert (settings.ROOT / d["file"]).exists(), d["file"]


def test_unique_ids():
    assert len({d["id"] for d in DOCS}) == len(DOCS)


def test_fifteen_schemes_five_per_amc():
    assert len(SCHEMES) == 15
    for amc in ("SBI", "ICICI", "HDFC"):
        assert sum(1 for s in SCHEMES if any(d["amc"] == amc and d["scheme"] == s for d in DOCS)) == 5


def test_every_scheme_has_2026_document():
    for s in SCHEMES:
        assert any(d["scheme"] == s and d["doc_date"].startswith("2026") for d in DOCS), s


def test_every_scheme_has_sid_and_each_amc_a_factsheet():
    for s in SCHEMES:
        assert any(d["scheme"] == s and d["doc_type"] == "SID" for d in DOCS), s
    for amc in ("SBI", "ICICI", "HDFC"):
        assert any(d["amc"] == amc and d["doc_type"] == "Factsheet" for d in DOCS), amc


def test_urls_official():
    allowed = ("hdfcfund.com", "sbimf.com", "icicipruamc.com")
    for d in DOCS:
        assert d["url"].startswith("https://") and any(a in d["url"] for a in allowed), d["url"]

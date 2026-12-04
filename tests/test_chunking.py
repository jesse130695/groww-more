"""Phase 2 checks: chunks are complete, sized, tagged and traceable."""
import json
from collections import defaultdict

import yaml

from config import settings

CHUNKS = [json.loads(l) for l in open(settings.CHUNKS_FILE, encoding="utf-8")]
SCHEMES = {d["scheme"] for d in yaml.safe_load(settings.CORPUS_FILE.read_text()) if d["scheme"] != "ALL"}
TOPICS = defaultdict(set)
for c in CHUNKS:
    TOPICS[c["scheme"]].update(c["topics"])


def test_all_schemes_have_chunks():
    assert {c["scheme"] for c in CHUNKS} == SCHEMES


def test_core_topics_per_scheme():
    for s in SCHEMES:
        for t in ("exit_load", "min_investment", "benchmark", "riskometer"):
            assert t in TOPICS[s], (s, t)
        if "ELSS" in s:
            assert "lock_in" in TOPICS[s], s


def test_sizes():
    assert max(c["words"] for c in CHUNKS) <= 500
    assert sum(c["kind"] == "text" and c["words"] < 15 for c in CHUNKS) <= 5


def test_ids_unique_and_metadata():
    assert len({c["chunk_id"] for c in CHUNKS}) == len(CHUNKS)
    for c in CHUNKS:
        for k in ("doc_id", "amc", "scheme", "doc_type", "doc_date", "url", "section", "pages"):
            assert c[k], (c["chunk_id"], k)


def test_factsheet_chunks_only_for_our_schemes():
    assert all(c["scheme"] in SCHEMES for c in CHUNKS if c["kind"] == "factsheet")


def test_hdfc_elss_lockin_found_despite_wording():
    hits = [c for c in CHUNKS if c["doc_id"] == "hdfc-elss-tax-saver-fund-kim" and "lock_in" in c["topics"]]
    assert any("three years" in c["text"] for c in hits)


def test_table_rows_carry_scheme_name():
    for c in CHUNKS:
        if c["kind"] == "table":
            assert c["text"].startswith(c["scheme"] + " | ")

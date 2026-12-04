"""Phase 7 checks: facts table, suggestions, compare, statements."""
import json
import re

import pytest

from app import compare, facts, suggestions
from app.answer import ask
from config import settings

ROWS = facts.rows()
SCHEMES = facts.schemes()


def test_facts_table_complete():
    assert len(SCHEMES) == 15 and len(ROWS) == 15 * 9
    applicable = [r for r in ROWS if r["method"] != "Not applicable"]
    assert sum(r["value"] is not None for r in applicable) >= 115


def test_every_value_is_traceable():
    for r in ROWS:
        if r["value"] and r["method"] != "Not applicable":
            assert r["url"] and r["url"].startswith("https://") and r["doc_date"] and r["quote"], (r["scheme"], r["field"])


def test_no_value_is_a_maximum_or_return():
    for r in ROWS:
        if r["value"]:
            assert not re.search(r"maximum|upto|up to \d|permissible", r["value"], re.I), (r["scheme"], r["field"], r["value"])
            assert not re.search(r"return|cagr", r["value"].replace("Total Returns Index", ""), re.I), (r["scheme"], r["field"])


def test_known_values():
    v = lambda s, f: (facts.get(s, f)["value"] or "")
    assert "nil" in v("ICICI Prudential ELSS - Tax Saver Fund", "exit_load").lower()
    assert "3 years" in v("HDFC ELSS - Tax Saver Fund", "lock_in")
    assert v("HDFC Liquid Fund", "riskometer").lower() == "low to moderate"
    assert "0.72" in v("ICICI Prudential Large Cap Fund", "expense_ratio")
    assert "1 month" in v("ICICI Prudential Large Cap Fund", "exit_load")


def test_every_scheme_has_a_riskometer():
    assert all(facts.get(s, "riskometer")["value"] for s in SCHEMES)


@pytest.mark.parametrize("scheme", SCHEMES)
def test_suggestions_only_for_answerable_fields(scheme):
    qs = suggestions.for_scheme(scheme, n=10)
    assert qs
    for q in qs:
        field = next(f for f, t in suggestions.TEMPLATES.items() if t.format(s=scheme) == q)
        assert facts.get(scheme, field)["value"]


def test_typeahead_keywords():
    assert any("exit load" in q for q in suggestions.typeahead("exit", scheme="SBI Liquid Fund"))
    assert any("lock-in" in q for q in suggestions.typeahead("lock", scheme="SBI ELSS Tax Saver Fund"))
    assert any("capital-gains" in q for q in suggestions.typeahead("capital gain"))
    assert any("HDFC Liquid Fund" in q for q in suggestions.typeahead("hdfc liquid exit"))
    assert not any("lock-in" in q for q in suggestions.typeahead("lock", scheme="SBI Liquid Fund"))


def test_compare_rows_sources_and_no_returns():
    c = compare.compare("HDFC Flexi Cap Fund", "SBI Flexicap Fund")
    assert [r["field"] for r in c["rows"]] == compare.COMPARE_FIELDS
    for r in c["rows"]:
        for side in ("a", "b"):
            if not (r[side]["value"] or "").startswith("None"):  # "no lock-in" needs no source
                assert r[side]["source_url"].startswith("https://")
    assert not any("return" in r["label"].lower() for r in c["rows"])
    assert "better" not in json.dumps(c).lower()


def test_compare_differs_flag():
    rows = {r["field"]: r for r in compare.compare("HDFC Liquid Fund", "HDFC Flexi Cap Fund")["rows"]}
    assert rows["riskometer"]["differs"] and rows["exit_load"]["differs"]


def test_statements_guides():
    g = json.loads(settings.STATEMENTS_FILE.read_text())["guides"]
    assert {x["id"] for x in g} >= {"capital_gains", "cas", "account_statement"}
    for x in g:
        assert x["source_url"].startswith("https://") and x["steps"]
    r = ask("How do I download my capital gains statement?")
    assert r["type"] == "statements" and "hdfcfund.com" in r["source_url"] and r.get("steps")
    r = ask("Where can I get my CAS?")
    assert "amfiindia.com" in r["source_url"]


def test_facts_first_expense_ratio_is_actual_not_maximum():
    r = ask("What is the expense ratio?", scheme="ICICI Prudential Large Cap Fund")
    assert "0.72" in r["answer"] and "2.10" not in r["answer"] and r["source_title"].startswith("Factsheet")


def test_missing_expense_ratio_points_to_factsheet():
    r = ask("What is the expense ratio?", scheme="SBI Nifty Index Fund")
    assert "isn't stated" in r["answer"] and r["source_url"].startswith("https://")


def test_riskometer_from_facts_with_source():
    r = ask("What is the riskometer level?", scheme="HDFC Liquid Fund")
    assert "Low To Moderate" in r["answer"] and r["source_url"] and r["last_updated"]


def test_explainers_and_no_lock_in():
    from app.answer import ask
    for q in ["What is an index fund?", "what is a liquid fund"]:
        r = ask(q)
        assert r["type"] == "fact" and r["source_url"] and r["last_updated"]
    r = ask("Does ICICI Prudential Large Cap Fund have a lock-in?")
    assert r["type"] == "fact" and "no lock-in" in r["answer"] and r["source_url"]

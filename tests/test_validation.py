"""Phase 6 checks: generation is validated; bad LLM output never reaches the user."""
import json
import re

import pytest

from app.answer import ask
from app.validation import numbers_in, validate


def fake_llm(answer, chunk="C1"):
    return lambda messages: json.dumps({"answer": answer, "chunk": chunk})


def chunk_number(messages, n=1):
    """Pull a real number from chunk Cn of the prompt, so the fake answer is grounded."""
    ctx = messages[1]["content"]
    part = ctx.split(f"[C{n}]")[1].split("[C")[0]
    return re.search(r"\d+(\.\d+)?%|₹\s?[\d,]+", part).group(0)


Q = "What is the minimum SIP amount for SBI Liquid Fund?"  # exit load is now facts-first, so use a field that goes through the LLM


def test_grounded_llm_answer_is_used():
    def llm(m):
        return json.dumps({"answer": f"The exit load on day 1 is {chunk_number(m)} of redemption proceeds.", "chunk": "C1"})
    r = ask(Q, llm=llm, trace=True)
    assert r["type"] == "fact" and r["trace"]["method"] == "llm"
    assert r["source_url"].startswith("https://") and r["last_updated"]


def test_fabricated_number_rejected_and_template_used():
    r = ask(Q, llm=fake_llm("The exit load is 7.77% if redeemed within 99 days."), trace=True)
    assert r["trace"]["validation"]["ok"] is False
    assert "7.77" not in r["answer"] and r["trace"]["method"] in ("facts", "template")


def test_more_than_three_sentences_trimmed():
    ok, reasons, out = validate("One. Two. Three. Four.", "chunk text")
    assert ok and len(re.findall(r"\.", out)) == 3 and "trimmed to 3 sentences" in reasons


def test_invalid_chunk_id_falls_back():
    r = ask(Q, llm=fake_llm("Some answer.", chunk="C9"), trace=True)
    assert r["trace"]["method"] in ("facts", "template") and r["source_url"]


def test_not_found_from_llm():
    # a field the facts table does not hold → not found
    r = ask("Who is the fund manager of SBI Liquid Fund?", llm=fake_llm("NOT_FOUND"))
    assert r["type"] == "not_found" and r.get("suggestions")
    # a field the facts table holds → answered from the checked facts instead
    r = ask(Q, llm=fake_llm("NOT_FOUND"))
    assert r["type"] == "fact" and r["source_url"]


def test_advice_wording_rejected():
    ok, reasons, _ = validate("This is a good investment and you should buy it.", "")
    assert not ok and "advice wording" in reasons


def test_return_wording_rejected_but_benchmark_name_allowed():
    assert not validate("The fund returned 12% last year.", "12%")[0]
    assert not validate("Its 3-year CAGR is 14.2%.", "3 14.2%")[0]
    assert not validate("It delivered 18.5% returns.", "18.5%")[0]
    # an index fund's stated objective mentions returns without claiming any figure
    assert validate("The scheme seeks to track the returns of the Nifty 50 index.", "Nifty 50")[0]
    assert validate("The benchmark is the NIFTY 500 Total Returns Index.", "NIFTY 500 Total Returns Index")[0]


def test_numbers_match_with_formatting_differences():
    assert numbers_in("₹1,000") == numbers_in("1000") == {"1000"}


def test_no_llm_still_answers_with_source():
    r = ask("Can I redeem HDFC ELSS before 3 years?", llm=None, trace=True)
    assert r["type"] == "fact" and re.search(r"(three|3) years", r["answer"]) and r["source_url"] and r["last_updated"]


@pytest.mark.parametrize("q", ["What is the riskometer?", "What is the exit load?", "What is the benchmark?"])
def test_every_fact_answer_has_one_link_and_date(q):
    r = ask(q, scheme="HDFC Liquid Fund")
    if r["type"] == "fact":
        assert r["source_url"] and r["last_updated"] and len(r["answer"].split(". ")) <= 3


def test_cache_reuses_llm_answers_only(monkeypatch):
    from app import answer as A
    calls = []

    def fake_ask(q, amc, scheme, llm, trace):
        calls.append(q)
        return {"type": "fact", "answer": "x", "method": "llm"}

    monkeypatch.setattr(A, "_ask", fake_ask)
    A.ask("What is the exit load?", scheme="SBI Liquid Fund")
    r = A.ask("what is the exit load", scheme="SBI Liquid Fund")
    assert len(calls) == 1 and r["cached"]


def test_template_answers_are_not_cached(monkeypatch):
    from app import answer as A
    calls = []
    monkeypatch.setattr(A, "_ask", lambda *a: calls.append(1) or {"type": "fact", "answer": "x", "method": "template"})
    A.ask("Q1", scheme="SBI Liquid Fund")
    A.ask("Q1", scheme="SBI Liquid Fund")
    assert len(calls) == 2


def test_pii_question_not_kept_in_trace():
    r = ask("My PAN is ABCDE1234F, what is the exit load?", trace=True)
    assert r["type"] == "pii" and r["trace"]["question_logged"] is None
    assert "ABCDE1234F" not in json.dumps(r)


def test_refusal_and_returns_have_links():
    assert ask("Should I buy SBI Liquid Fund?")["source_url"]
    r = ask("What is the 1 year return of ICICI Prudential Liquid Fund?")
    assert r["type"] == "returns" and "icicipruamc.com" in r["source_url"]

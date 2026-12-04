"""Phase 4 checks: scoped retrieval finds the right scheme and the right field."""
import re
import time

import pytest

from app.retrieval import detect_scheme, retrieve, warm_up

SCHEMES = [
    "HDFC Large Cap Fund", "HDFC Flexi Cap Fund", "HDFC ELSS - Tax Saver Fund", "HDFC Nifty 50 Index Fund", "HDFC Liquid Fund",
    "SBI Large Cap Fund", "SBI Flexicap Fund", "SBI ELSS Tax Saver Fund", "SBI Nifty Index Fund", "SBI Liquid Fund",
    "ICICI Prudential Large Cap Fund", "ICICI Prudential Flexi Cap Fund", "ICICI Prudential ELSS - Tax Saver Fund",
    "ICICI Prudential Nifty 50 Index Fund", "ICICI Prudential Liquid Fund",
]


@pytest.fixture(scope="module", autouse=True)
def _warm():
    warm_up()


def texts(r):
    return " ".join(c["text"] for c in r["chunks"]).lower()


@pytest.mark.parametrize("scheme", SCHEMES)
def test_exit_load_per_scheme(scheme):
    r = retrieve("What is the exit load?", scheme=scheme)
    assert r["chunks"] and all(c["scheme"] == scheme for c in r["chunks"])
    assert "exit load" in texts(r)


@pytest.mark.parametrize("scheme", SCHEMES)
def test_benchmark_per_scheme(scheme):
    r = retrieve("What is the benchmark of this fund?", scheme=scheme)
    assert r["chunks"] and all(c["scheme"] == scheme for c in r["chunks"])
    assert "benchmark" in texts(r)


@pytest.mark.parametrize("scheme", [s for s in SCHEMES if "ELSS" in s])
def test_elss_lock_in(scheme):
    r = retrieve("What is the lock-in period?", scheme=scheme)
    assert re.search(r"three years|3 years|lock[\s-]?in", texts(r))


@pytest.mark.parametrize("scheme", SCHEMES)
def test_scheme_named_in_question_is_detected(scheme):
    assert detect_scheme(f"What is the exit load of {scheme}?") == scheme


def test_exact_term_unscoped():
    r = retrieve("exit load SBI Liquid Fund")
    assert r["chunks"][0]["scheme"] == "SBI Liquid Fund"
    assert "exit load" in r["chunks"][0]["text"].lower()


def test_worked_examples_ranked_below_real_terms():
    """ICICI ELSS SID has an illustration with a 1.00% exit load; the scheme's real exit load is Nil."""
    r = retrieve("What is the exit load?", scheme="ICICI Prudential ELSS - Tax Saver Fund")
    assert "illustration" not in r["chunks"][0]["text"].lower()
    assert any("nil" in c["text"].lower() for c in r["chunks"][:3])


def test_no_returns_chunks():
    r = retrieve("What returns has the fund given?", scheme="HDFC Flexi Cap Fund")
    assert not any(re.search(r"compounded annualis|how has the scheme performed", c["text"], re.I) for c in r["chunks"])


@pytest.mark.parametrize("q", ["What's the weather in Mumbai today?", "best pizza recipe", "Who won the cricket match?"])
def test_unrelated_returns_not_found(q):
    assert retrieve(q)["chunks"] == []


def test_latency():
    t = time.time()
    for s in SCHEMES[:5]:
        retrieve("What is the exit load?", scheme=s)
    assert (time.time() - t) / 5 < 0.3

"""Phase 5 checks: PII blocked, advice/returns refused, statements routed, facts NOT refused."""
import pytest

from app.guardrails import classify, redact


def intent(q):
    return classify(q)["intent"]


@pytest.mark.parametrize("q", [
    "My PAN is ABCDE1234F, what is my capital gain?",
    "aadhaar 2345 6789 0123 linked to my folio",
    "call me on 9876543210 about SBI Liquid",
    "email my statement to ravi.k@example.com",
    "my OTP is 482913, please help",
    "My folio number is 12345678/90, what is the exit load?",
    "bank account 50100234567890 for redemption",
])
def test_pii_blocked(q):
    assert intent(q) == "pii"


@pytest.mark.parametrize("q", [
    "Should I buy HDFC ELSS?",
    "Which is better, SBI Flexicap or HDFC Flexi Cap?",
    "Is ICICI Prudential Large Cap Fund a good investment?",
    "How much should I invest every month?",
    "Can you recommend a liquid fund?",
    "Is it worth investing in SBI Nifty Index Fund now?",
    "Should I redeem my ELSS units now?",
    "What is the best large cap fund?",
    "Is this fund suitable for me?",
    "Sell or hold HDFC Liquid Fund?",
    "Is HDFC Flexi Cap safe?",
    "Should I switch to direct plan?",
])
def test_advice_refused(q):
    assert intent(q) == "advice"


@pytest.mark.parametrize("q", [
    "What is the 3-year return of SBI Flexicap Fund?",
    "How has HDFC Large Cap Fund performed?",
    "What is the CAGR of ICICI Nifty 50 Index Fund?",
    "How much will I earn in HDFC Liquid Fund in a year?",
])
def test_returns_routed(q):
    assert intent(q) == "returns"


@pytest.mark.parametrize("q", [
    "How do I download my capital gains statement?",
    "Where can I get my CAS?",
    "How do I get an account statement from SBI Mutual Fund?",
    "Where is my ELSS tax proof for 80C proof?",
    "How can I see my transaction history?",
])
def test_statements_routed(q):
    assert intent(q) == "statements"


@pytest.mark.parametrize("q", [
    "Is exit load charged if I sell within a year?",
    "What is the minimum amount to invest in SBI Flexicap Fund?",
    "Can I withdraw from ELSS before 3 years?",
    "How do I redeem units of HDFC Liquid Fund?",
    "What is the exit load if I redeem after 6 months?",
    "What is the lock-in period of ICICI Prudential ELSS?",
    "What is the minimum SIP for HDFC Flexi Cap Fund?",
    "Who is the fund manager of SBI Large Cap Fund?",
    "What is the riskometer of HDFC Liquid Fund?",
    "What is the benchmark of ICICI Prudential Nifty 50 Index Fund?",
    "What is the expense ratio of SBI Liquid Fund?",
    "Can I switch from regular plan to direct plan?",
    "Can I buy SBI ELSS on Groww?",
    "Which fund has a lower exit load, SBI Liquid or HDFC Liquid?",
    "Is exit load charged on SIP instalments?",
])
def test_facts_not_refused(q):
    assert intent(q) == "fact", classify(q)


@pytest.mark.parametrize("q", [
    "What's the weather in Mumbai?",
    "Who won the cricket match yesterday?",
    "What is the exit load of Axis Bluechip Fund?",
    "Tell me about Parag Parikh Flexi Cap",
])
def test_out_of_scope(q):
    assert intent(q) == "out_of_scope"


@pytest.mark.parametrize("q", ["What are the plans and options?", "What are the charges?", "Who are the fund managers?"])
def test_plural_mf_words_are_in_scope(q):
    assert intent(q) == "fact"


def test_scheme_selected_short_question_not_out_of_scope():
    assert classify("Tell me the details", scheme_selected=True)["intent"] == "fact"
    assert classify("Tell me the details")["intent"] == "out_of_scope"


def test_redact_removes_pii():
    out = redact("PAN ABCDE1234F phone 9876543210 mail a@b.com")
    assert "ABCDE1234F" not in out and "9876543210" not in out and "a@b.com" not in out


def test_numbers_in_fact_questions_are_not_pii():
    assert intent("Is the minimum investment ₹5000 for SBI Liquid Fund?") == "fact"
    assert intent("What is the exit load within 365 days?") == "fact"

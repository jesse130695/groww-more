"""Phase 8 API tests (offline: LLM disabled by conftest)."""
import logging
from fastapi.testclient import TestClient
from app.main import app

c = TestClient(app)


def test_routes():
    assert c.get("/api/health").json()["ok"]
    assert [a["amc"] for a in c.get("/api/amcs").json()] == ["SBI", "ICICI", "HDFC"]
    assert len(c.get("/api/schemes?amc=HDFC").json()) == 5
    assert len(c.get("/api/fact-card?scheme=HDFC Liquid Fund").json()["fields"]) == 9
    assert c.get("/api/compare?a=HDFC Liquid Fund&b=SBI Liquid Fund").json()["rows"]
    assert c.get("/api/statements").json()["guides"]
    src = c.get("/api/sources").json()
    assert len(src) == 32 and all(d["url"].startswith("https://") for d in src)
    assert c.get("/").status_code == 200 and "Facts-only. No investment advice." in c.get("/").text


def test_bad_input():
    assert c.get("/api/schemes?amc=XYZ").status_code == 404
    assert c.get("/api/fact-card?scheme=Fake").status_code == 404
    assert c.post("/api/ask", json={"question": ""}).status_code == 422
    assert c.post("/api/ask", json={"question": "x" * 501}).status_code == 422


def test_refusal_has_link_and_alternatives():
    r = c.post("/api/ask", json={"question": "Should I invest in HDFC Flexi Cap Fund?"}).json()
    assert r["type"] == "refusal" and r["source_url"] and len(r["suggestions"]) == 2


def test_pii_not_logged(caplog):
    with caplog.at_level(logging.INFO, logger="groww_more"):
        r = c.post("/api/ask", json={"question": "my PAN is ABCDE1234F, what is exit load?"}).json()
    assert r["type"] == "pii"
    assert "ABCDE1234F" not in caplog.text and "[redacted: PII]" in caplog.text


def test_suggest_typeahead():
    assert c.get("/api/suggest?q=exit&scheme=SBI Liquid Fund").json()["items"]
    assert len(c.get("/api/suggest").json()["items"]) == 3

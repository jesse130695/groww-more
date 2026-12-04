"""Phase 8: FastAPI app. Serves the API (Architecture §13) and the Emerald vault web UI."""
import json
import logging
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from config import settings
from config.prompts import DISCLAIMER, INDEPENDENCE_NOTE
from app import answer, compare as cmp, facts, suggestions
from app.guardrails import classify

log = logging.getLogger("groww_more")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

WEB = Path(__file__).resolve().parent.parent / "web"
app = FastAPI(title="Groww More", docs_url="/api/docs", openapi_url="/api/openapi.json")
STATE = {"ready": False, "error": None, "started": time.time()}


@app.on_event("startup")
def _startup():
    try:
        from app.retrieval import warm_up
        warm_up()
        STATE["ready"] = True
    except Exception as e:  # app still serves facts/compare/statements without the index
        STATE["error"] = type(e).__name__
        log.exception("warm-up failed")


def _amc_of(scheme: str) -> str | None:
    for r in facts.rows():
        if r["scheme"] == scheme:
            return r["amc"]
    return None


def _check_scheme(scheme: str):
    if scheme not in facts.schemes():
        raise HTTPException(404, "Unknown scheme")


@app.get("/api/health")
def health():
    return {"ok": True, "index_ready": STATE["ready"], "error": STATE["error"],
            "llm_configured": bool(settings.GROQ_API_KEY),
            "model": settings.LLM_MODEL, "amc_mode": settings.AMC_MODE}


@app.get("/api/meta")
def meta():
    return {"disclaimer": DISCLAIMER, "independence": INDEPENDENCE_NOTE}


@app.get("/api/amcs")
def amcs():
    out = []
    for a in settings.AMCS:
        n = len({r["scheme"] for r in facts.rows() if r["amc"] == a})
        out.append({"amc": a, "schemes": n, "factsheet": answer.factsheet(a)})
    return out


@app.get("/api/schemes")
def schemes(amc: str = Query(...)):
    if amc not in settings.AMCS:
        raise HTTPException(404, "Unknown AMC")
    seen, out = set(), []
    for r in facts.rows():
        if r["amc"] == amc and r["scheme"] not in seen:
            seen.add(r["scheme"])
            cat = facts.get(r["scheme"], "category")
            out.append({"scheme": r["scheme"], "category": (cat or {}).get("value")})
    return out


@app.get("/api/fact-card")
def fact_card(scheme: str = Query(...)):
    _check_scheme(scheme)
    amc = _amc_of(scheme)
    return {"scheme": scheme, "amc": amc, "factsheet": answer.factsheet(amc), "fields": facts.card(scheme)}


@app.get("/api/suggest")
def suggest(scheme: str | None = None, q: str | None = None):
    if scheme and scheme not in facts.schemes():
        scheme = None
    if q and q.strip():
        return {"items": suggestions.typeahead(q, scheme=scheme)}
    return {"items": suggestions.for_scheme(scheme) if scheme else [g[0] for g in suggestions.GENERAL[:3]]}


class Ask(BaseModel):
    question: str = Field(..., min_length=1, max_length=500)
    amc: str | None = None
    scheme: str | None = None


@app.post("/api/ask")
def ask(body: Ask):
    amc = body.amc if body.amc in settings.AMCS else None
    scheme = body.scheme if body.scheme in facts.schemes() else None
    if scheme and not amc:
        amc = _amc_of(scheme)
    t = time.time()
    try:
        r = answer.ask(body.question, amc=amc, scheme=scheme)
    except Exception:
        log.exception("ask failed")
        raise HTTPException(500, "Something went wrong. Please try again.")
    if r.get("type") in ("refusal", "returns", "out_of_scope", "not_found", "pii") and not r.get("suggestions"):
        r["suggestions"] = (suggestions.for_scheme(scheme) if scheme else [g[0] for g in suggestions.GENERAL])[:2]
    # Never log question text when PII is detected.
    pii = r.get("type") == "pii" or classify(body.question, scheme_selected=bool(scheme)) == "pii"
    q = "[redacted: PII]" if pii else body.question[:120]
    log.info("ask type=%s scheme=%s ms=%d q=%r", r.get("type"), scheme, (time.time() - t) * 1000, q)
    return r


@app.get("/api/compare")
def compare(a: str, b: str):
    _check_scheme(a); _check_scheme(b)
    return cmp.compare(a, b)


@app.get("/api/statements")
def statements():
    return json.loads(settings.STATEMENTS_FILE.read_text())


@app.get("/api/sources")
def sources():
    docs = [{"amc": c["amc"], "scheme": None if c.get("scheme") in (None, "ALL") else c["scheme"], "doc_type": c["doc_type"],
             "date": answer.nice_date(c["doc_date"]) if c.get("doc_date") else None, "url": c["url"]}
            for c in answer.corpus() if c["amc"] in settings.AMCS]
    return sorted(docs, key=lambda d: (d["amc"], d["scheme"] or "", d["doc_type"]))


app.mount("/static", StaticFiles(directory=WEB), name="static")


@app.get("/")
def index():
    return FileResponse(WEB / "index.html")

"""End-to-end answering: guardrails → retrieval → generation → validation → response object.

ask(question, amc=None, scheme=None, llm=None, trace=False) -> response dict
Every factual response carries exactly one source link and the source document's own date.
"""
from __future__ import annotations

import json
from datetime import date
from functools import lru_cache

import yaml

from app import facts, guardrails, retrieval, suggestions
from app.generation import Busy, generate
from app.validation import template_answer, validate
from config import prompts, settings

AMC_NAMES = {"SBI": "SBI Mutual Fund", "ICICI": "ICICI Prudential Mutual Fund", "HDFC": "HDFC Mutual Fund"}
AMFI_CAS = {"title": "AMFI — Download Consolidated Account Statement (CAS)", "url": "https://www.amfiindia.com/online-center/download-cas"}


@lru_cache(maxsize=1)
def corpus() -> list[dict]:
    return yaml.safe_load(settings.CORPUS_FILE.read_text())


def factsheet(amc: str) -> dict:
    d = next(d for d in corpus() if d["amc"] == amc and d["doc_type"] == "Factsheet")
    return {"title": f"{AMC_NAMES[amc]} factsheet", "url": d["url"], "date": d["doc_date"]}


def nice_date(iso: str) -> str:
    return date.fromisoformat(iso).strftime("%-d %b %Y")


def source_title(c: dict) -> str:
    kind = {"KIM": "Key Information Memorandum", "SID": "Scheme Information Document", "Factsheet": "Factsheet"}[c["doc_type"]]
    return f"{kind} — {c['scheme']}"


def response(type_, answer, source=None, last_updated=None, snippet=None, extra=None):
    r = {"type": type_, "answer": answer, "source_url": None, "source_title": None, "last_updated": None, "source_snippet": None}
    if source:
        r["source_url"], r["source_title"] = source["url"], source["title"]
    if last_updated:
        r["last_updated"] = nice_date(last_updated)
    if snippet:
        r["source_snippet"] = snippet[:300]
    r.update(extra or {})
    return r


def _statements(question: str, amc: str | None) -> dict:
    data = json.loads(settings.STATEMENTS_FILE.read_text()) if settings.STATEMENTS_FILE.exists() else {}
    guide = None
    for g in data.get("guides", []):
        if any(k in question.lower() for k in g["keywords"]) and (g.get("amc") in (None, amc)):
            guide = g
            break
    if guide:
        return response("statements", guide["answer"], {"title": guide["source_title"], "url": guide["source_url"]},
                        guide.get("date"), extra={"steps": guide.get("steps", [])})
    return response("statements",
                    "You can get a Consolidated Account Statement (CAS) covering all your mutual fund holdings by email "
                    "from the registrars CAMS or KFintech, or on MFCentral. AMFI's page lists the official links.",
                    AMFI_CAS)


_CACHE: dict = {}
_CACHE_MAX = 512


def _cache_key(question, amc, scheme):
    return (" ".join(question.lower().split()).rstrip("?. "), amc, scheme)


TOPIC_TO_FIELD = {"exit_load": "exit_load", "lock_in": "lock_in", "riskometer": "riskometer", "benchmark": "benchmark",
                  "expense_ratio": "expense_ratio", "aum": "aum", "category": "category"}


def facts_answer(question: str, topics: list[str], scheme: str | None) -> dict | None:
    """Answer from the hand-checked facts table when RAG cannot (e.g. riskometer levels live only in images)."""
    if not scheme:
        return None
    fields = [TOPIC_TO_FIELD[t] for t in topics if t in TOPIC_TO_FIELD]
    if "min_investment" in topics or "sip" in topics:
        fields.insert(0, "min_sip" if "sip" in topics or "sip" in question.lower() else "min_lumpsum")
    if len(set(fields)) != 1:
        return None
    r = facts.get(scheme, fields[0])
    if r and r["value"] is None and fields[0] in ("expense_ratio", "aum"):
        what = "actual expense ratio" if fields[0] == "expense_ratio" else "current AUM"
        fs = factsheet(r["amc"])
        return response("fact", f"The {what} of {scheme} isn't stated in the official documents I use. "
                                f"Check {AMC_NAMES[r['amc']]}'s latest factsheet or expense-ratio disclosure on its website.",
                        fs, fs["date"], extra={"scheme": scheme, "method": "facts"})
    if r and fields[0] == "lock_in" and (r["value"] or "").startswith("None"):
        cat = facts.get(scheme, "category")  # no lock-in: cite the scheme document that states its category
        if cat and cat.get("url"):
            kind = {"KIM": "Key Information Memorandum", "SID": "Scheme Information Document"}.get(cat["source_type"], cat["source_type"])
            return response("fact", f"{scheme} has no lock-in period; its scheme documents list it as {cat['value']} and state no lock-in.",
                            {"title": f"{kind} — {scheme}", "url": cat["url"]}, cat["doc_date"], None, {"scheme": scheme, "method": "facts"})
    if not r or not r["value"] or not r["url"]:
        return None
    label = r["label"] if r["label"][:3].isupper() else r["label"][0].lower() + r["label"][1:]
    v = r["value"].rstrip(".")
    text = (f"The {label} of {scheme} is as follows: {v}." if ";" in v or v.startswith("For ") else f"The {label} of {scheme} is {v}.") \
        if not v.startswith("None") else f"{scheme} has no lock-in period."
    if fields[0] == "expense_ratio":
        v = r["value"].replace("(Direct Plan)", "").replace("(Direct plan)", "").strip()
        text = f"The expense ratio of {scheme} (Direct plan) is {v.rstrip('.')}."
    kind = {"KIM": "Key Information Memorandum", "SID": "Scheme Information Document", "Factsheet": "Factsheet"}.get(r["source_type"], r["source_type"])
    return response("fact", text, {"title": f"{kind} — {scheme}" if r["source_type"] != "Scheme page" else f"{r['amc']} Mutual Fund scheme page — {scheme}", "url": r["url"]},
                    r["doc_date"], r.get("quote"), {"scheme": scheme, "method": "facts"})


def explainer(question: str) -> dict | None:
    """Fixed definitions for general terms, each restating one cited document sentence."""
    f = settings.STATEMENTS_FILE.parent / "explainers.json"
    if not f.exists():
        return None
    q = " ".join(question.lower().replace("?", " ").split())
    for e in json.loads(f.read_text())["items"]:
        if any(p in q for p in e["patterns"]):
            return response("fact", e["answer"], {"title": e["source_title"], "url": e["source_url"]}, e["date"],
                            e["quote"], {"method": "explainer"})
    return None


def ask(question: str, amc: str | None = None, scheme: str | None = None, llm=None, trace: bool = False) -> dict:
    """Cached for repeated questions (demo use), except with a test LLM or a trace."""
    if llm is None and not trace:
        key = _cache_key(question, amc, scheme)
        if key in _CACHE:
            return {**_CACHE[key], "cached": True}
        resp = _ask(question, amc, scheme, None, False)
        if resp["type"] in ("fact", "not_found") and resp.get("method") == "llm":
            if len(_CACHE) >= _CACHE_MAX:
                _CACHE.pop(next(iter(_CACHE)))
            _CACHE[key] = resp
        return resp
    return _ask(question, amc, scheme, llm, trace)


def _ask(question: str, amc: str | None, scheme: str | None, llm, trace: bool) -> dict:
    t = {"question_logged": None}
    g = guardrails.classify(question, scheme_selected=bool(scheme))
    t["guardrail"] = g
    t["question_logged"] = None if g["intent"] == "pii" else question

    if g["intent"] == "pii":
        return _finish(response("pii", prompts.PII_TEXT, extra={"blocked": g["reason"]}), t, trace)
    if g["intent"] == "advice":
        return _finish(response("refusal", prompts.REFUSAL_TEXT, prompts.EDUCATION_LINK), t, trace)
    if g["intent"] == "out_of_scope":
        return _finish(response("out_of_scope", prompts.OUT_OF_SCOPE_TEXT), t, trace)

    scheme = scheme or retrieval.detect_scheme(question)
    amc = amc or (scheme and scheme.split()[0]) or retrieval.detect_amc(question)

    if g["intent"] == "returns":
        a = amc or "HDFC"
        fs = factsheet(a)
        text = prompts.RETURNS_TEXT.format(amc_name=AMC_NAMES[a])
        return _finish(response("returns", text, fs, fs["date"]), t, trace)
    if g["intent"] == "statements":
        return _finish(_statements(question, amc), t, trace)

    # ---- facts-first for values that live only in factsheets or images (actual TER, AUM, riskometer):
    # SIDs state the MAXIMUM TER allowed, which retrieval would otherwise surface.
    ex = explainer(question)
    if ex:
        t["method"] = "explainer"
        return _finish(ex, t, trace)
    pre_topics = sorted(retrieval.detect_topics(question))
    if scheme and set(pre_topics) & {"expense_ratio", "aum", "riskometer", "exit_load", "lock_in"}:
        fa = facts_answer(question, pre_topics, scheme)
        if fa:
            t["method"] = "facts-first"
            return _finish(fa, t, trace)

    # ---- fact: retrieval → generation → validation
    r = retrieval.retrieve(question, amc=amc, scheme=scheme)
    t["retrieval"] = {k: r[k] for k in ("scope", "topics", "best_similarity")}
    t["chunks"] = [{k: c[k] for k in ("chunk_id", "doc_type", "doc_date", "section", "score", "similarity")} for c in r["chunks"]]
    scope = scheme or (AMC_NAMES.get(amc) if amc else "these schemes")
    if not r["chunks"]:
        fa = facts_answer(question, r["topics"], scheme)
        if fa:
            t["method"] = "facts"
            return _finish(fa, t, trace)
        return _finish(_not_found(scope, scheme), t, trace)

    chunks = r["chunks"]
    chosen, answer, method = None, None, None
    try:
        g_out = generate(question, chunks, llm=llm)
    except Busy:
        g_out = None
        t["llm"] = "rate limited"
    if g_out is not None:
        t["llm_raw"] = g_out["raw"]
        idx = g_out["chunk"].upper().lstrip("C")
        if idx.isdigit() and 1 <= int(idx) <= len(chunks):
            chosen = chunks[int(idx) - 1]
            ok, reasons, cleaned = validate(g_out["answer"], chosen["text"])
            t["validation"] = {"ok": ok, "reasons": reasons}
            if ok:
                answer, method = cleaned, "llm"
            elif reasons == ["not found"]:
                fa = facts_answer(question, r["topics"], scheme)
                if fa:
                    t["method"] = "facts"
                    return _finish(fa, t, trace)
                return _finish(_not_found(scope, scheme), t, trace)
        else:
            t["validation"] = {"ok": False, "reasons": ["invalid chunk id"]}
    else:
        t.setdefault("llm", "unavailable")

    if answer is None:  # fallback 1: hand-checked facts table; fallback 2: sentence from the document
        fa = facts_answer(question, r["topics"], scheme)
        if fa:
            t["method"] = "facts"
            return _finish(fa, t, trace)
        tmpl = template_answer(question, r["topics"], chunks)
        if not tmpl:
            return _finish(_not_found(scope, scheme), t, trace)
        answer, chosen = tmpl
        method = "template"

    t["method"] = method
    src = {"title": source_title(chosen), "url": chosen["url"]}
    return _finish(response("fact", answer, src, chosen["doc_date"], chosen["text"], {"scheme": chosen["scheme"], "method": method}), t, trace)


def _not_found(scope: str, scheme: str | None) -> dict:
    return response("not_found", prompts.NOT_FOUND_TEXT.format(scope=scope),
                    extra={"suggestions": suggestions.for_scheme(scheme) if scheme else suggestions.typeahead("")})


def _finish(resp: dict, t: dict, trace: bool) -> dict:
    if trace:
        resp["trace"] = t
    if "suggestions" not in resp and resp.get("scheme"):
        asked = set(retrieval.detect_topics(t.get("question_logged") or ""))
        resp["suggestions"] = suggestions.for_scheme(resp["scheme"], n=8, exclude_topics=asked)[:3]
    return resp

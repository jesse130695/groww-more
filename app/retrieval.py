"""RAG stage 4 — Retrieval.

retrieve(question, amc=None, scheme=None) -> list of up to TOP_K chunks.

1. Scope: the scheme/AMC the user picked; if none, the scheme or AMC named in the question.
2. Vector search (bge-small, same model as Phase 3) + BM25 keyword search, each top CANDIDATES.
3. Reciprocal Rank Fusion, with a bonus for chunks tagged with the question's topic.
4. Drop performance/returns chunks (returns are never shown).
5. Freshness: for the same scheme and topic, a newer document ranks above an older one.
6. If the best vector similarity is below MIN_SIMILARITY → [] (not found).
"""
from __future__ import annotations
from pathlib import Path

import json
import re
from collections import defaultdict
from functools import lru_cache

import chromadb
from fastembed import TextEmbedding
from rank_bm25 import BM25Okapi

from config import settings
from pipeline.p2_chunking import TOPIC_RE

RRF_K = 60
TOPIC_BONUS = 0.01      # topic tagged anywhere in the chunk
HEAD_BONUS = 0.02       # topic appears in the chunk's heading or first 300 characters
KIM_BONUS = 0.004       # KIMs are the concise official summary
NEWER_BONUS = 0.008     # within a scheme, the newer document wins (outweighs KIM_BONUS)

# Documents' own wording for each topic, added to the keyword query (e.g. HDFC never says "lock-in").
EXPAND = {
    "lock_in": "lock in three years redeemed completion allotment",
    "min_investment": "minimum application amount purchase multiples thereafter",
    "sip": "minimum sip installment",
    "exit_load": "exit load redeemed switched out allotment",
    "riskometer": "riskometer risk scheme",
    "benchmark": "benchmark index tri total return",
    "expense_ratio": "total expense ratio ter",
}

PERFORMANCE = re.compile(
    r"how has the scheme performed|scheme performance|compounded annualis|cagr|returns? of .{0,60}as on|"
    r"since inception\s+returns|\bperformance\b.{0,40}\breturns?\b|past performance",
    re.I,
)
# Worked examples in SIDs ("Say, in the above illustration the exit load is 1.00%") are not the scheme's facts.
ILLUSTRATION = re.compile(r"\billustrat|\bfor example\b|\be\.g\.|\bsay,|\bscenario\s*\d|\bhypothetical|\bassume\b|\bsuppose\b", re.I)
ILLUSTRATION_PENALTY = 0.03
TOKEN = re.compile(r"[a-z0-9]+")
STOP = set("the a an of for is what are in on to and or how do does i my me with by be this that it which from at as".split())


def tokens(text: str) -> list[str]:
    return [t for t in TOKEN.findall(text.lower()) if t not in STOP]


# ---------------------------------------------------------------- scope detection
SCHEME_ALIASES = {
    "HDFC Large Cap Fund": [r"hdfc\s+large\s*cap", r"hdfc\s+top\s*100"],
    "HDFC Flexi Cap Fund": [r"hdfc\s+flexi\s*cap", r"hdfc\s+equity\s+fund"],
    "HDFC ELSS - Tax Saver Fund": [r"hdfc\s+(elss|tax\s*saver)"],
    "HDFC Nifty 50 Index Fund": [r"hdfc\s+(nifty|index)"],
    "HDFC Liquid Fund": [r"hdfc\s+liquid"],
    "SBI Large Cap Fund": [r"sbi\s+(large\s*cap|blue\s*chip)"],
    "SBI Flexicap Fund": [r"sbi\s+flexi\s*cap"],
    "SBI ELSS Tax Saver Fund": [r"sbi\s+(elss|tax\s*saver|long\s+term\s+equity)"],
    "SBI Nifty Index Fund": [r"sbi\s+(nifty|index)"],
    "SBI Liquid Fund": [r"sbi\s+liquid"],
    "ICICI Prudential Large Cap Fund": [r"icici(\s+pru(dential)?)?\s+(large\s*cap|blue\s*chip)"],
    "ICICI Prudential Flexi Cap Fund": [r"icici(\s+pru(dential)?)?\s+flexi\s*cap"],
    "ICICI Prudential ELSS - Tax Saver Fund": [r"icici(\s+pru(dential)?)?\s+(elss|tax\s*saver|long\s+term\s+equity)"],
    "ICICI Prudential Nifty 50 Index Fund": [r"icici(\s+pru(dential)?)?\s+(nifty|index)"],
    "ICICI Prudential Liquid Fund": [r"icici(\s+pru(dential)?)?\s+liquid"],
}
SCHEME_RE = {s: re.compile("|".join(p), re.I) for s, p in SCHEME_ALIASES.items()}
AMC_RE = {"HDFC": re.compile(r"\bhdfc\b", re.I), "SBI": re.compile(r"\bsbi\b", re.I), "ICICI": re.compile(r"\bicici\b", re.I)}


def detect_scheme(q: str) -> str | None:
    hits = [s for s, rx in SCHEME_RE.items() if rx.search(q)]
    return hits[0] if len(hits) == 1 else None


def detect_amc(q: str) -> str | None:
    hits = [a for a, rx in AMC_RE.items() if rx.search(q)]
    return hits[0] if len(hits) == 1 else None


def detect_topics(q: str) -> set[str]:
    return {t for t, rx in TOPIC_RE.items() if rx.search(q)} | (
        {"lock_in"} if re.search(r"\block|withdraw .*before|3 years", q, re.I) else set()
    ) | ({"min_investment"} if re.search(r"minimum|min\.?\s|how much .*(start|invest)", q, re.I) else set())


# ---------------------------------------------------------------- resources (loaded once)
@lru_cache(maxsize=1)
def _resources():
    model = TextEmbedding(settings.EMBED_MODEL, cache_dir=str(settings.MODEL_CACHE), local_files_only=True) \
        if settings.MODEL_CACHE.exists() else TextEmbedding(settings.EMBED_MODEL)
    chroma_dir = settings.CHROMA_DIR
    if settings.READ_ONLY_FS:
        import shutil
        chroma_dir = Path("/tmp/chroma")
        if not chroma_dir.exists():
            shutil.copytree(settings.CHROMA_DIR, chroma_dir)
    col = chromadb.PersistentClient(path=str(chroma_dir)).get_collection(settings.COLLECTION)
    chunks = {}
    for line in open(settings.CHUNKS_FILE, encoding="utf-8"):
        c = json.loads(line)
        if c["amc"] in settings.AMCS:
            c["is_performance"] = bool(PERFORMANCE.search(c["section"] + " " + c["text"][:400]))
            chunks[c["chunk_id"]] = c
    # one BM25 index per scheme (scope is almost always a scheme) + one global
    groups = defaultdict(list)
    for c in chunks.values():
        groups[c["scheme"]].append(c["chunk_id"])
    groups["__all__"] = list(chunks)
    bm25 = {}
    for g, ids in groups.items():
        bm25[g] = (BM25Okapi([tokens(c["scheme"] + " " + c["section"] + " " + chunks[i]["text"]) for i in ids for c in [chunks[i]]]), ids)
    return model, col, chunks, bm25


def warm_up() -> None:
    model, *_ = _resources()
    next(iter(model.embed(["warm up"])))


# ---------------------------------------------------------------- retrieve
def retrieve(question: str, amc: str | None = None, scheme: str | None = None, k: int = settings.TOP_K) -> dict:
    model, col, chunks, bm25 = _resources()
    scheme = scheme or detect_scheme(question)
    amc = amc or (scheme and chunks_scheme_amc(chunks, scheme)) or detect_amc(question)
    topics = detect_topics(question)

    where = {"scheme": scheme} if scheme else ({"amc": amc} if amc else None)

    # vector search
    qv = next(iter(model.embed([question]))).tolist()
    vr = col.query(query_embeddings=[qv], n_results=settings.CANDIDATES * 3, where=where)
    vec_ids = vr["ids"][0]
    sims = {i: 1 - d for i, d in zip(vec_ids, vr["distances"][0])}

    # keyword search within the same scope
    group = scheme if scheme else "__all__"
    index, ids = bm25[group]
    scores = index.get_scores(tokens(question + " " + " ".join(EXPAND.get(t, "") for t in topics)))
    ranked = sorted(range(len(ids)), key=lambda i: -scores[i])
    kw_ids = [ids[i] for i in ranked if scores[i] > 0 and (not amc or chunks[ids[i]]["amc"] == amc)][: settings.CANDIDATES * 3]

    # fuse
    fused = defaultdict(float)
    for rank, cid in enumerate(vec_ids):
        fused[cid] += 1 / (RRF_K + rank)
    for rank, cid in enumerate(kw_ids):
        fused[cid] += 1 / (RRF_K + rank)

    candidates = []
    for cid, score in fused.items():
        c = chunks.get(cid)
        if not c or c["is_performance"]:
            continue
        if ILLUSTRATION.search(c["text"]):
            score -= ILLUSTRATION_PENALTY
        hit = topics & set(c["topics"])
        if hit:
            score += TOPIC_BONUS
            head = c["section"] + " " + c["text"][:300]
            if any(TOPIC_RE[t].search(head) for t in hit):
                score += HEAD_BONUS
            if c["doc_type"] == "KIM":
                score += KIM_BONUS
        candidates.append((score, c))

    # freshness: within one scheme, chunks from that scheme's newest document get a bonus
    newest = defaultdict(str)
    for _, c in candidates:
        newest[c["scheme"]] = max(newest[c["scheme"]], c["doc_date"])
    dated = {s: {c["doc_date"] for _, c in candidates if c["scheme"] == s} for s in newest}
    candidates = [(s + (NEWER_BONUS if len(dated[c["scheme"]]) > 1 and c["doc_date"] == newest[c["scheme"]] else 0), c)
                  for s, c in candidates]

    candidates.sort(key=lambda x: -x[0])
    best_sim = max((sims.get(c["chunk_id"], 0) for _, c in candidates[:k]), default=0)
    if not candidates or best_sim < settings.MIN_SIMILARITY:
        return {"chunks": [], "scope": {"amc": amc, "scheme": scheme}, "topics": sorted(topics), "best_similarity": round(best_sim, 3)}

    out = []
    for score, c in candidates[:k]:
        out.append({**{k2: c[k2] for k2 in ("chunk_id", "doc_id", "amc", "scheme", "doc_type", "doc_date", "url", "section", "pages", "kind", "topics", "text")},
                    "score": round(score, 4), "similarity": round(sims.get(c["chunk_id"], 0), 3)})
    return {"chunks": out, "scope": {"amc": amc, "scheme": scheme}, "topics": sorted(topics), "best_similarity": round(best_sim, 3)}


def chunks_scheme_amc(chunks: dict, scheme: str) -> str | None:
    for c in chunks.values():
        if c["scheme"] == scheme:
            return c["amc"]
    return None

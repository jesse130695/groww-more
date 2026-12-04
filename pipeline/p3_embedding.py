"""RAG stage 3 — Embedding.

Embeds every chunk with BAAI/bge-small-en-v1.5 (FastEmbed, local, no API key) and stores
vectors + text + metadata in a persistent ChromaDB collection (cosine distance).

The embedded text is "{scheme} | {section} | topics: ... | {text}" so the scheme, section and
topic tags pull similar questions towards the right chunk. Phase 4 embeds questions with
the same model.

Run: python -m pipeline.p3_embedding
"""
from __future__ import annotations

import json
import time

import chromadb
from fastembed import TextEmbedding

from config import settings

BATCH = 64
TOPIC_WORDS = {
    "exit_load": "exit load", "lock_in": "lock-in period", "min_investment": "minimum investment amount",
    "sip": "SIP", "benchmark": "benchmark index", "riskometer": "riskometer risk level",
    "expense_ratio": "expense ratio", "fund_manager": "fund manager", "plans_options": "plans and options",
    "objective": "investment objective", "asset_allocation": "asset allocation", "aum": "AUM",
    "statements": "account statement", "tax": "tax", "redemption": "redemption", "category": "scheme category",
}


def embed_text(c: dict) -> str:
    topics = ", ".join(TOPIC_WORDS[t] for t in c["topics"] if t in TOPIC_WORDS)
    return f"{c['scheme']} | {c['section']} | topics: {topics} | {c['text']}"


def metadata(c: dict) -> dict:
    """Chroma metadata must be flat scalars; lists become comma strings, topics also as booleans for filtering."""
    m = {k: c[k] for k in ("doc_id", "amc", "scheme", "category", "doc_type", "doc_date", "url", "section", "kind", "words")}
    m["pages"] = ",".join(map(str, c["pages"]))
    m["topics"] = ",".join(c["topics"])
    for t in TOPIC_WORDS:
        m[f"t_{t}"] = t in c["topics"]
    return m


def get_model() -> TextEmbedding:
    return TextEmbedding(settings.EMBED_MODEL)


def main(resume: bool = False) -> None:
    """Full rebuild by default. resume=True keeps stored vectors and embeds only missing chunks
    (used when a long run is interrupted; chunk IDs are stable, so nothing is duplicated)."""
    t0 = time.time()
    chunks = [json.loads(l) for l in open(settings.CHUNKS_FILE, encoding="utf-8")]
    model = get_model()

    client = chromadb.PersistentClient(path=str(settings.CHROMA_DIR))
    meta = {"hnsw:space": "cosine", "embed_model": settings.EMBED_MODEL}
    if resume:
        col = client.get_or_create_collection(settings.COLLECTION, metadata=meta)
        have = set(col.get(include=[])["ids"])
        wanted = {c["chunk_id"] for c in chunks}
        stale = list(have - wanted)
        if stale:  # chunks that no longer exist after re-chunking
            col.delete(ids=stale)
        todo = [c for c in chunks if c["chunk_id"] not in have]
        print(f"resume: {len(have)} stored, {len(stale)} stale removed, {len(todo)} to embed")
    else:
        try:
            client.delete_collection(settings.COLLECTION)
        except Exception:  # noqa: BLE001
            pass
        col = client.create_collection(settings.COLLECTION, metadata=meta)
        todo = chunks

    vectors = [[0.0] * 384]
    for i in range(0, len(todo), BATCH):
        batch = todo[i:i + BATCH]
        vectors = [v.tolist() for v in model.embed([embed_text(c) for c in batch], batch_size=BATCH)]
        col.add(
            ids=[c["chunk_id"] for c in batch],
            embeddings=vectors,
            documents=[c["text"] for c in batch],
            metadatas=[metadata(c) for c in batch],
        )

    size_mb = sum(f.stat().st_size for f in settings.CHROMA_DIR.rglob("*") if f.is_file()) / 1e6
    summary = {
        "model": settings.EMBED_MODEL,
        "dimensions": len(vectors[0]),
        "vectors": col.count(),
        "chunks": len(chunks),
        "index_mb": round(size_mb, 1),
        "seconds": round(time.time() - t0, 1),
    }
    (settings.PROCESSED_DIR / "embed_report.json").write_text(json.dumps(summary, indent=2))
    with open(settings.LOG_DIR / "phase3.log", "a") as log:
        log.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} phase3 {json.dumps(summary)}\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    import sys
    main(resume="--resume" in sys.argv)

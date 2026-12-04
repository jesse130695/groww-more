"""Phase 3 checks: index complete, same model, sanity queries hit the right scheme."""
import json

import chromadb
import pytest
from fastembed import TextEmbedding

from config import settings

COL = chromadb.PersistentClient(path=str(settings.CHROMA_DIR)).get_collection(settings.COLLECTION)


@pytest.fixture(scope="module")
def model():
    return TextEmbedding(settings.EMBED_MODEL)


def query(model, q, where=None, n=3):
    v = next(iter(model.embed([q]))).tolist()
    return COL.query(query_embeddings=[v], n_results=n, where=where)


def test_vector_count_equals_chunk_count():
    n = sum(1 for _ in open(settings.CHUNKS_FILE, encoding="utf-8"))
    assert COL.count() == n


def test_index_built_with_configured_model():
    assert COL.metadata["embed_model"] == settings.EMBED_MODEL


def test_sanity_hdfc_elss_lock_in(model):
    r = query(model, "HDFC ELSS lock-in period")
    assert any(m["scheme"] == "HDFC ELSS - Tax Saver Fund" for m in r["metadatas"][0])


def test_sanity_scoped_exit_load(model):
    r = query(model, "What is the exit load?", where={"scheme": "SBI Liquid Fund"})
    assert all(m["scheme"] == "SBI Liquid Fund" for m in r["metadatas"][0])
    assert any("exit_load" in m["topics"] for m in r["metadatas"][0])

# Phase 3 — Embedding report

| Item | Value |
|---|---|
| Model | BAAI/bge-small-en-v1.5 (FastEmbed, local, 384 dimensions) |
| Vector DB | ChromaDB, persistent, collection `mf_chunks`, cosine distance |
| Vectors | 6,068 (= chunks) |
| Index size | 68.2 MB |
| Build time | ~33 min on 2 CPU cores (one run stopped at the workspace's 30-min limit at 5,568; resumed for the rest) |
| Question embedding | ~12–15 ms per question after warm-up |

Embedded text = `scheme | section | topics | chunk text`, so scheme names and topic tags pull questions to the right chunks.

## Sanity queries (no scope filter, top 3)

| Question | Top results |
|---|---|
| HDFC ELSS lock-in period | ICICI ELSS SID "Lock-in period" (0.76) · HDFC ELSS SID (0.76) · HDFC ELSS SID (0.74) |
| Exit load of SBI Liquid Fund | SBI Liquid SID load structure (0.85) · SBI Liquid SID "Load structure" (0.84) · SBI Liquid KIM (0.83) |
| Benchmark of ICICI Prudential Nifty 50 Index Fund | ICICI Nifty 50 SID (0.90, a returns-table row) · SID cover (0.89) · "How has the scheme performed?" (0.88) |

## Inputs for Phase 4 (Retrieval)
- Without a scheme filter, a similar scheme from another AMC can rank first (ICICI for an HDFC question) → retrieval filters by the scheme the user picked, or by the scheme named in the question.
- Returns/performance tables score high on benchmark questions → retrieval drops "scheme performance" chunks, since returns are never shown.
- Exact terms ("exit load", "lock-in") → BM25 keyword search fused with vector search.

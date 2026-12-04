"""Runs the offline RAG build: Phase 1 Loading → Phase 2 Chunking → Phase 3 Embedding.

Run: python -m pipeline.build_all
"""
import time

from pipeline import p1_loading, p2_chunking, p3_embedding

if __name__ == "__main__":
    for name, phase in (("1 Loading", p1_loading), ("2 Chunking", p2_chunking), ("3 Embedding", p3_embedding)):
        t0 = time.time()
        print(f"\n=== Phase {name} ===")
        phase.main()
        print(f"--- Phase {name} done in {time.time() - t0:.0f}s")

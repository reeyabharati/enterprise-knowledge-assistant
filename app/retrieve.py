import json
import os
import sys

import faiss
import numpy as np
from sentence_transformers import CrossEncoder, SentenceTransformer

from app.index import CHUNKS_FILE, INDEX_FILE, MODEL_NAME

QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
CANDIDATES = int(os.getenv("RERANK_CANDIDATES", "20"))

_model = None
_reranker = None
_index = None
_chunks = None


def _load():
    global _model, _index, _chunks
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
        _index = faiss.read_index(str(INDEX_FILE))
        _chunks = json.loads(CHUNKS_FILE.read_text())


def _rerank_enabled(rerank):
    if rerank is None:
        return os.getenv("RERANK", "0") == "1"
    return rerank


def search(question, k=5, rerank=None):
    """Return the k most relevant chunks. Set RERANK=1 to rerank candidates."""
    global _reranker
    _load()
    use_rerank = _rerank_enabled(rerank)
    n = max(k, CANDIDATES) if use_rerank else k
    n = min(n, _index.ntotal)

    query = _model.encode([QUERY_PREFIX + question], normalize_embeddings=True)
    scores, ids = _index.search(np.asarray(query, dtype="float32"), n)

    results = []
    for score, chunk_id in zip(scores[0], ids[0]):
        chunk = dict(_chunks[chunk_id])
        chunk["score"] = float(score)
        results.append(chunk)

    if use_rerank:
        if _reranker is None:
            _reranker = CrossEncoder(RERANK_MODEL)
        pairs = [(question, c["text"]) for c in results]
        rerank_scores = _reranker.predict(pairs)
        for chunk, rs in zip(results, rerank_scores):
            chunk["rerank_score"] = float(rs)
        results.sort(key=lambda c: c["rerank_score"], reverse=True)

    return results[:k]


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "What are the functions of the NIST Cybersecurity Framework?"
    print(f"Question: {question}\n")
    for r in search(question):
        print(f"[{r['score']:.3f}] {r['source']} | page {r['page']}")
        print(r["text"][:300].replace("\n", " "))
        print()
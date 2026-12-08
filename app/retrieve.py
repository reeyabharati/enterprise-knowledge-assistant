import json
import os
import re
import sys

import faiss
import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import CrossEncoder, SentenceTransformer

from app.index import CHUNKS_FILE, INDEX_FILE, MODEL_NAME

QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
CANDIDATES = int(os.getenv("RERANK_CANDIDATES", "30"))
RRF_K = 60  # standard constant for reciprocal rank fusion

_model = None
_reranker = None
_index = None
_chunks = None
_bm25 = None


def _tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def _load():
    global _model, _index, _chunks, _bm25
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
        _index = faiss.read_index(str(INDEX_FILE))
        _chunks = json.loads(CHUNKS_FILE.read_text())
        _bm25 = BM25Okapi([_tokenize(c["text"]) for c in _chunks])


def _flag(name, override):
    if override is None:
        return os.getenv(name, "0") == "1"
    return override


def search(question, k=5, rerank=None, hybrid=None):
    """Return the k most relevant chunks.

    HYBRID=1 adds keyword (BM25) search; RERANK=1 reorders candidates with a cross-encoder.
    """
    global _reranker
    _load()
    use_rerank = _flag("RERANK", rerank)
    use_hybrid = _flag("HYBRID", hybrid)

    depth = max(k, CANDIDATES) if (use_rerank or use_hybrid) else k
    depth = min(depth, _index.ntotal)

    query = _model.encode([QUERY_PREFIX + question], normalize_embeddings=True)
    query = np.asarray(query, dtype="float32")
    _, ids = _index.search(query, depth)
    dense_ids = [int(i) for i in ids[0]]

    if use_hybrid:
        bm25_scores = _bm25.get_scores(_tokenize(question))
        sparse_ids = [int(i) for i in np.argsort(bm25_scores)[::-1][:depth]]
        fused = {}
        for ranking in (dense_ids, sparse_ids):
            for rank, chunk_id in enumerate(ranking, start=1):
                fused[chunk_id] = fused.get(chunk_id, 0.0) + 1.0 / (RRF_K + rank)
        candidate_ids = sorted(fused, key=fused.get, reverse=True)[:depth]
    else:
        candidate_ids = dense_ids

    results = []
    for chunk_id in candidate_ids:
        chunk = dict(_chunks[chunk_id])
        # score is always the embedding similarity, so it stays comparable across modes
        chunk["score"] = float(np.dot(query[0], _index.reconstruct(chunk_id)))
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
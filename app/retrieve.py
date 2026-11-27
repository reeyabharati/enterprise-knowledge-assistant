import json
import sys

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from app.index import CHUNKS_FILE, INDEX_FILE, MODEL_NAME

QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

_model = None
_index = None
_chunks = None


def _load():
    global _model, _index, _chunks
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
        _index = faiss.read_index(str(INDEX_FILE))
        _chunks = json.loads(CHUNKS_FILE.read_text())


def search(question, k=5):
    """Return the k most relevant chunks for a question."""
    _load()
    query = _model.encode([QUERY_PREFIX + question], normalize_embeddings=True)
    scores, ids = _index.search(np.asarray(query, dtype="float32"), k)
    results = []
    for score, chunk_id in zip(scores[0], ids[0]):
        chunk = dict(_chunks[chunk_id])
        chunk["score"] = float(score)
        results.append(chunk)
    return results


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "What are the functions of the NIST Cybersecurity Framework?"
    print(f"Question: {question}\n")
    for r in search(question):
        print(f"[{r['score']:.3f}] {r['source']} | page {r['page']}")
        print(r["text"][:300].replace("\n", " "))
        print()
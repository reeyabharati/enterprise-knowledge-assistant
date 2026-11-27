import json
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from app.chunk import build_chunks

MODEL_NAME = "BAAI/bge-small-en-v1.5"
INDEX_DIR = Path("data/index")
INDEX_FILE = INDEX_DIR / "faiss.index"
CHUNKS_FILE = INDEX_DIR / "chunks.json"


def build_index(data_dir="data"):
    chunks = build_chunks(data_dir)
    print(f"Embedding {len(chunks)} chunks...")

    model = SentenceTransformer(MODEL_NAME)
    texts = [c["text"] for c in chunks]
    embeddings = model.encode(
        texts,
        batch_size=32,
        normalize_embeddings=True,
        show_progress_bar=True,
    )
    embeddings = np.asarray(embeddings, dtype="float32")

    index = faiss.IndexFlatIP(embeddings.shape[1])
    index.add(embeddings)

    INDEX_DIR.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(INDEX_FILE))
    CHUNKS_FILE.write_text(json.dumps(chunks, ensure_ascii=False, indent=2))
    print(f"Saved index with {index.ntotal} vectors to {INDEX_DIR}/")


if __name__ == "__main__":
    build_index()
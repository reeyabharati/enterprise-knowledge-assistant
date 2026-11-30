import os
import sys
from pathlib import Path

from app.extract import extract_pages

CHUNK_WORDS = int(os.getenv("CHUNK_WORDS", "160"))
OVERLAP_WORDS = int(os.getenv("OVERLAP_WORDS", "40"))
MIN_WORDS = 15        # skip chunks too short to be useful      # skip chunks too short to be useful


def chunk_text(text, chunk_words=CHUNK_WORDS, overlap_words=OVERLAP_WORDS):
    """Split text into overlapping chunks of about chunk_words words."""
    words = text.split()
    chunks = []
    step = chunk_words - overlap_words
    for start in range(0, len(words), step):
        piece = words[start:start + chunk_words]
        chunks.append(" ".join(piece))
        if start + chunk_words >= len(words):
            break
    return chunks


def build_chunks(data_dir="data"):
    """Read every PDF in data_dir and return a list of chunk dicts."""
    all_chunks = []
    for pdf_path in sorted(Path(data_dir).glob("*.pdf")):
        for page in extract_pages(pdf_path):
            for piece in chunk_text(page["text"]):
                if len(piece.split()) < MIN_WORDS:
                    continue
                all_chunks.append({
                    "id": len(all_chunks),
                    "source": page["source"],
                    "page": page["page"],
                    "text": piece,
                })
    return all_chunks


if __name__ == "__main__":
    data_dir = sys.argv[1] if len(sys.argv) > 1 else "data"
    chunks = build_chunks(data_dir)
    print(f"Total chunks: {len(chunks)}")

    counts = {}
    for c in chunks:
        counts[c["source"]] = counts.get(c["source"], 0) + 1
    for source, n in counts.items():
        print(f"  {source}: {n}")

    sample = chunks[len(chunks) // 2]
    print(f"\n--- sample chunk #{sample['id']} | {sample['source']} | page {sample['page']} ---")
    print(sample["text"])
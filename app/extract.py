import sys
from pathlib import Path

import pymupdf


def extract_pages(pdf_path):
    """Return a list of {source, page, text} dicts, one per non-empty page."""
    pdf_path = Path(pdf_path)
    pages = []
    with pymupdf.open(pdf_path) as doc:
        for page_number, page in enumerate(doc, start=1):
            text = page.get_text().strip()
            if text:
                pages.append({
                    "source": pdf_path.name,
                    "page": page_number,
                    "text": text,
                })
    return pages


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python -m app.extract data/yourfile.pdf")
        sys.exit(1)

    results = extract_pages(sys.argv[1])
    print(f"Extracted {len(results)} pages with text")
    for item in results[:3]:
        print(f"\n--- {item['source']} | page {item['page']} ---")
        print(item["text"][:500])
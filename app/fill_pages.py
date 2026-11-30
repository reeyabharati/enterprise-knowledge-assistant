import json
import re
import unicodedata
from pathlib import Path

from app.extract import extract_pages

QUESTIONS_FILE = Path("eval/questions.json")
DATA_DIR = Path("data")


def normalize(text):
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\u2019", "'").replace("\u2018", "'")
    text = text.replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", text).lower()


def load_pages():
    pages = {}
    for pdf in sorted(DATA_DIR.glob("*.pdf")):
        pages[pdf.name] = [(p["page"], normalize(p["text"])) for p in extract_pages(pdf)]
    return pages


def find_pages(pages, source, phrase):
    needle = normalize(phrase)
    return [n for n, text in pages.get(source, []) if needle in text]


def main():
    questions = json.loads(QUESTIONS_FILE.read_text())
    pages = load_pages()
    problems = 0

    for q in questions:
        if q["type"] == "unanswerable":
            for term in q.get("absent_terms", []):
                needle = normalize(term)
                hits = [(s, n) for s, plist in pages.items() for n, t in plist if needle in t]
                if hits:
                    problems += 1
                    print(f"Q{q['id']} WARNING: '{term}' appears in the documents: {hits[:3]}")
            print(f"Q{q['id']} (unanswerable) checked")
            continue

        expected = []
        for ev in q["evidence"]:
            found = find_pages(pages, ev["source"], ev["phrase"])
            if not found:
                problems += 1
                print(f"Q{q['id']} NOT FOUND in {ev['source']}: '{ev['phrase']}'")
            expected.append({"source": ev["source"], "pages": found})
        q["expected"] = expected
        summary = ", ".join(f"{e['source']} {e['pages']}" for e in expected)
        print(f"Q{q['id']}: {summary}")

    QUESTIONS_FILE.write_text(json.dumps(questions, indent=2, ensure_ascii=False) + "\n")
    print(f"\nDone. Problems to fix: {problems}")


if __name__ == "__main__":
    main()
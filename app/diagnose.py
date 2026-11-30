import json
from pathlib import Path

from app.retrieve import search

DEPTH = 30

questions = json.loads(Path("eval/questions.json").read_text())

for q in questions:
    if q["type"] == "unanswerable":
        continue
    results = search(q["question"], k=DEPTH)
    parts = []
    worst = 0
    for e in q["expected"]:
        pos = next(
            (i for i, r in enumerate(results, start=1)
             if r["source"] == e["source"] and r["page"] in e["pages"]),
            None,
        )
        parts.append(f"{e['source']} p{e['pages']}: " + (f"chunk #{pos}" if pos else f"not in top {DEPTH}"))
        worst = max(worst, pos or DEPTH + 1)
    if worst > 3:
        print(f"Q{q['id']}: " + " | ".join(parts))
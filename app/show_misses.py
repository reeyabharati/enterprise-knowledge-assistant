import json
from pathlib import Path

questions = {q["id"]: q for q in json.loads(Path("eval/questions.json").read_text())}
results = json.loads(Path("eval/retrieval_results.json").read_text())

for row in results["answerable"]:
    if row["rank"] is None:
        q = questions[row["id"]]
        expected = ", ".join(f"{e['source']} {e['pages']}" for e in q["expected"])
        print(f"Q{row['id']}: {row['question']}")
        print(f"  expected: {expected}")
        for r in row["retrieved"]:
            print(f"  got:      {r}")
        print()
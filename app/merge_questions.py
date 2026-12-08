import json
from pathlib import Path

main_file = Path("eval/questions.json")
extra_file = Path("eval/questions_batch2.json")

main = json.loads(main_file.read_text())
extra = json.loads(extra_file.read_text())

have = {q["id"] for q in main}
added = [q for q in extra if q["id"] not in have]
main.extend(added)

main_file.write_text(json.dumps(main, indent=2, ensure_ascii=False) + "\n")
print(f"Added {len(added)} questions; total is now {len(main)}")
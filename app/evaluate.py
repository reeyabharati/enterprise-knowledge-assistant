import json
import os
from pathlib import Path

from app.retrieve import search

QUESTIONS_FILE = Path("eval/questions.json")
RESULTS_FILE = Path(f"eval/results_{os.getenv('RUN_NAME', 'latest')}.json")
K_VALUES = (1, 3, 5)
MAX_K = max(K_VALUES)


def entry_hit(results, entry):
    """True if any retrieved chunk is on one of the entry's expected pages."""
    return any(
        r["source"] == entry["source"] and r["page"] in entry["pages"]
        for r in results
    )


def question_hit(results, expected):
    return all(entry_hit(results, e) for e in expected)


def first_rank(results, expected):
    """Smallest k at which every expected source/page is found, or None."""
    for k in range(1, len(results) + 1):
        if question_hit(results[:k], expected):
            return k
    return None


def pct(n, total):
    return f"{100 * n / total:.0f}%" if total else "n/a"


def main():
    questions = json.loads(QUESTIONS_FILE.read_text())
    answerable = [q for q in questions if q["type"] != "unanswerable"]
    unanswerable = [q for q in questions if q["type"] == "unanswerable"]

    rows = []
    for q in answerable:
        results = search(q["question"], k=MAX_K)
        rank = first_rank(results, q["expected"])
        rows.append({
            "id": q["id"],
            "type": q["type"],
            "question": q["question"],
            "rank": rank,
            "top_score": round(results[0]["score"], 3),
            "retrieved": [f"{r['source']} p{r['page']}" for r in results],
        })
        mark = f"rank {rank}" if rank else "MISS"
        print(f"Q{q['id']:>2} [{q['type']}] {mark:<8} top score {results[0]['score']:.3f}")

    print("\nRetrieval results (answerable questions)")
    groups = {"all": rows}
    for t in sorted({r["type"] for r in rows}):
        groups[t] = [r for r in rows if r["type"] == t]

    summary = {}
    for name, group in groups.items():
        total = len(group)
        hits = {k: sum(1 for r in group if r["rank"] and r["rank"] <= k) for k in K_VALUES}
        mrr = sum(1 / r["rank"] for r in group if r["rank"]) / total
        summary[name] = {
            "questions": total,
            **{f"hit@{k}": round(hits[k] / total, 3) for k in K_VALUES},
            "mrr": round(mrr, 3),
        }
        line = "  ".join(f"hit@{k}: {pct(hits[k], total)}" for k in K_VALUES)
        print(f"  {name:<12} n={total:<3} {line}  MRR: {mrr:.2f}")

    unans_rows = []
    for q in unanswerable:
        results = search(q["question"], k=MAX_K)
        unans_rows.append({
            "id": q["id"],
            "question": q["question"],
            "top_score": round(results[0]["score"], 3),
        })

    print("\nUnanswerable questions: top retrieval score")
    for r in unans_rows:
        print(f"  Q{r['id']:>2} {r['top_score']:.3f}  {r['question']}")

    if rows and unans_rows:
        lowest_answerable = min(r["top_score"] for r in rows)
        highest_unanswerable = max(r["top_score"] for r in unans_rows)
        print(f"\nLowest top score among answerable questions:  {lowest_answerable:.3f}")
        print(f"Highest top score among unanswerable questions: {highest_unanswerable:.3f}")
        if highest_unanswerable < lowest_answerable:
            cutoff = (lowest_answerable + highest_unanswerable) / 2
            print(f"A cutoff near {cutoff:.2f} would separate them on this question set.")
        else:
            print("The score ranges overlap, so one cutoff would not separate them perfectly.")

    RESULTS_FILE.write_text(json.dumps(
        {"summary": summary, "answerable": rows, "unanswerable": unans_rows},
        indent=2,
        ensure_ascii=False,
    ) + "\n")
    print(f"\nSaved details to {RESULTS_FILE}")


if __name__ == "__main__":
    main()
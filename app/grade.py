import json
import textwrap
from pathlib import Path

ANSWERS_FILE = Path("eval/answers.json")
GRADES_FILE = Path("eval/grades.json")
KEYS = {"c": "correct", "p": "partial", "w": "wrong"}


def wrap(text, indent="  "):
    return textwrap.fill(" ".join(text.split()), width=100,
                         initial_indent=indent, subsequent_indent=indent)


def summary(answers, grades):
    answerable = [a for a in answers.values() if a["type"] != "unanswerable"]
    unanswerable = [a for a in answers.values() if a["type"] == "unanswerable"]
    refused = [a for a in answerable if a["refused"]]
    answered = [a for a in answerable if not a["refused"]]
    marks = [grades[str(a["id"])] for a in answered if str(a["id"]) in grades]
    correct = marks.count("correct")
    partial = marks.count("partial")
    wrong = marks.count("wrong")

    print("\n" + "=" * 60)
    print("Summary")
    print(f"  Answerable questions: {len(answerable)}")
    print(f"  Refused (false refusals): {len(refused)}")
    print(f"  Answered: {len(answered)}; graded so far: {len(marks)}")
    print(f"  Graded correct / partial / wrong: {correct} / {partial} / {wrong}")
    if marks:
        print(f"  Accuracy when it answers: {correct}/{len(marks)} correct "
              f"({100 * correct / len(marks):.0f}%), "
              f"{correct + partial}/{len(marks)} at least partly correct")
    if len(marks) == len(answered) and answerable:
        print(f"  End to end, across all {len(answerable)} answerable questions: "
              f"{100 * correct / len(answerable):.0f}% correct, "
              f"{100 * (correct + partial) / len(answerable):.0f}% at least partly correct")
    if unanswerable:
        ok = sum(1 for a in unanswerable if a["refused"])
        print(f"  Unanswerable questions correctly refused: {ok} of {len(unanswerable)}")


def main():
    answers = json.loads(ANSWERS_FILE.read_text())
    grades = json.loads(GRADES_FILE.read_text()) if GRADES_FILE.exists() else {}

    todo = [
        a for a in sorted(answers.values(), key=lambda a: a["id"])
        if a["type"] != "unanswerable" and not a["refused"] and str(a["id"]) not in grades
    ]
    print(f"{len(todo)} answers to grade.  Keys: c = correct, p = partial, w = wrong, s = skip, q = quit")

    for n, a in enumerate(todo, start=1):
        print("\n" + "=" * 100)
        print(f"[{n}/{len(todo)}] Q{a['id']} ({a['type']})")
        print("Question:")
        print(wrap(a["question"]))
        print("Reference answer:")
        print(wrap(a["reference_answer"]))
        print("Model answer:")
        print(textwrap.indent(a["answer"].strip(), "  "))
        retrieved = ", ".join(f"{s['source']} p{s['page']}" for s in a["sources"])
        print("Passages it was given:")
        print(wrap(retrieved))

        while True:
            choice = input("Grade (c/p/w/s/q): ").strip().lower()
            if choice in KEYS or choice in ("s", "q"):
                break
            print("Please type c, p, w, s or q.")
        if choice == "q":
            break
        if choice == "s":
            continue
        grades[str(a["id"])] = KEYS[choice]
        GRADES_FILE.write_text(json.dumps(grades, indent=2) + "\n")

    summary(answers, grades)


if __name__ == "__main__":
    main()
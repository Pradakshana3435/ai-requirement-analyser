"""Print the lowest-rated suggestions with the rater's notes, so they can be studied.

    python tools/low_rated.py                       (improved_requirement and acceptance_criteria, rated 1 or 2)
    python tools/low_rated.py user_story 3          (another kind, rated 3 or lower)
"""
import csv
import glob
import os
import sys

FOLDER = "data/eval/ratings"


def main():
    kinds = [sys.argv[1]] if len(sys.argv) > 1 else ["improved_requirement", "acceptance_criteria"]
    limit = float(sys.argv[2]) if len(sys.argv) > 2 else 2
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    shown = 0
    for path in sorted(glob.glob(os.path.join(FOLDER, "*.csv"))):
        with open(path, encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        if not rows or "accurate_yes_no" not in rows[0]:
            continue
        for r in rows:
            try:
                score = float(r.get("usefulness_1_to_5", ""))
            except ValueError:
                continue
            if r.get("kind") in kinds and score <= limit:
                shown += 1
                print(f"--- {r['kind']} | {r['document']} {r['requirement']} | usefulness {score:g} | accurate: {r.get('accurate_yes_no')}")
                print(f"REQUIREMENT: {r.get('requirement_text')}")
                print(f"SUGGESTION:  {r.get('suggestion')}")
                print(f"BA NOTE:     {r.get('notes') or '(none)'}\n")
    print(f"{shown} row(s) shown.")


if __name__ == "__main__":
    main()
"""Summarises the hand ratings used in the evaluation report.

From the project root:
    python tools\\rating_summary.py

Reads, from data/eval/ratings (or output/eval if that folder has no copy):
    unmatched_rated.csv      column valid_yes_no   -> adjusted issue precision
    review_sheet_rated.csv   columns usefulness_1_to_5, accurate_yes_no, kind
                             -> average usefulness and share accurate
Predicted findings are counted from output/eval/results/*.json (the saved 22-document run).
Ratings are by the project author; they are not independent.
"""
import csv
import glob
import json
import os

RESULTS = "output/eval/results"
RATINGS_DIRS = ["data/eval/ratings", "output/eval"]


def rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def yes(value):
    return value.strip().lower().startswith("y")


def find(name):
    for d in RATINGS_DIRS:
        path = os.path.join(d, name)
        if os.path.exists(path):
            return path
    return None


def count_predicted():
    total = 0
    for p in glob.glob(f"{RESULTS}/*.json"):
        if p.endswith(".meta.json"):
            continue
        with open(p, encoding="utf-8") as f:
            total += len(json.load(f)["findings"])
    return total


def main():
    predicted = count_predicted()

    path = find("unmatched_rated.csv")
    if path:
        unmatched = rows(path)
        marked = [r for r in unmatched if r["valid_yes_no"].strip()]
        if marked and predicted:
            share = sum(yes(r["valid_yes_no"]) for r in marked) / len(marked)
            matched = predicted - len(unmatched)
            adjusted = (matched + share * len(unmatched)) / predicted
            print(f"Unmatched findings marked: {len(marked)} of {len(unmatched)}")
            print(f"Share of unmatched that are valid: {share:.0%}")
            print(f"Adjusted issue precision: {adjusted:.1%}  (was {matched / predicted:.1%})")
    else:
        print("unmatched_rated.csv not found.")

    path = find("review_sheet_rated.csv")
    if path:
        rated = [r for r in rows(path) if r["usefulness_1_to_5"].strip()]
        if rated:
            scores = [float(r["usefulness_1_to_5"]) for r in rated]
            print(f"\nSuggestions rated: {len(rated)}")
            print(f"Average usefulness: {sum(scores) / len(scores):.2f} / 5")
            accurate = sum(yes(r["accurate_yes_no"]) for r in rated) / len(rated)
            print(f"Marked accurate: {accurate:.0%}")
            for kind in sorted({r["kind"] for r in rated}):
                ks = [float(r["usefulness_1_to_5"]) for r in rated if r["kind"] == kind]
                print(f"  {kind}: {sum(ks) / len(ks):.2f} ({len(ks)} rated)")


if __name__ == "__main__":
    main()
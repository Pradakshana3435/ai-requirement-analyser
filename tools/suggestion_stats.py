"""Objective checks on the saved evaluation results, to measure the effect of prompt changes.

    python tools/suggestion_stats.py                    (results in output/eval/results)
    python tools/suggestion_stats.py output/eval_new    (another results folder, e.g. from --tag)

Reports how many 'improved requirement' suggestions are essentially a copy of the source sentence.
"""
import glob
import json
import os
import re
import sys
from difflib import SequenceMatcher

NEAR_COPY = 0.95


def norm(text):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).split())


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "output/eval"
    paths = sorted(p for p in glob.glob(os.path.join(folder, "results", "*.json")) if not p.endswith(".meta.json"))
    if not paths:
        sys.exit(f"No result files in {folder}/results")
    total = copies = flagged_total = flagged_copies = 0
    for path in paths:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        text = {r["req_id"]: r["text"] for r in data["requirements"]}
        flagged = {rid for fnd in data["findings"] for rid in fnd["req_ids"]}
        for s in data["suggestions"]:
            if s["kind"] != "improved_requirement":
                continue
            same = SequenceMatcher(None, norm(text.get(s["req_id"], "")), norm(s["content"])).ratio() >= NEAR_COPY
            total += 1
            copies += same
            if s["req_id"] in flagged:
                flagged_total += 1
                flagged_copies += same
    print(f"{len(paths)} documents, {total} improved-requirement suggestions")
    print(f"Near copies of the source (similarity >= {NEAR_COPY:.0%}): {copies} ({copies / total:.0%})" if total else "none")
    if flagged_total:
        print(f"  for requirements that have a finding: {flagged_copies} of {flagged_total}")
    unflagged = total - flagged_total
    if unflagged:
        print(f"  for requirements with no finding: {copies - flagged_copies} of {unflagged}")


if __name__ == "__main__":
    main()
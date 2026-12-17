"""Builds a fresh sample for the Business Analyst: improved requirements and acceptance
criteria only, from the tuned and the held-out results, skipping rows already rated.

From the project root:
    python tools/round2_sheet.py
"""
import csv
import glob
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models import AnalysisResult  # noqa: E402

TUNED = "output/eval_v2/results"
HELDOUT = "output/heldout_v2/results"
RATED = "data/eval/ratings/1_suggestions_to_rate_rated.csv"
OUT = "output/round2/review_sheet_round2.csv"
PER_KIND = {"tuned": 8, "heldout": 4}   # rows per kind from each set
SEED = 42

COLUMNS = ["document", "requirement", "requirement_text", "source_quote", "kind",
           "suggestion", "usefulness_1_to_5", "accurate_yes_no", "notes"]


def _value(x):
    return str(getattr(x, "value", x))


def kind_name(raw):
    k = str(raw).lower()
    if "improved" in k:
        return "improved_requirement"
    if "acceptance" in k:
        return "acceptance_criteria"
    return None


def load_rated():
    done = set()
    if not os.path.exists(RATED):
        print(f"WARNING: {RATED} not found; nothing will be excluded")
        return done
    with open(RATED, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            k = kind_name(row.get("kind", ""))
            if k:
                done.add((row["document"].strip(), row["requirement"].strip(), k))
    return done


def collect(folder, rated):
    """Returns {kind: {document: [row, ...]}} for suggestions not yet rated."""
    out = {"improved_requirement": {}, "acceptance_criteria": {}}
    if not os.path.isdir(folder):
        print(f"WARNING: {folder} not found; skipped")
        return out
    for path in sorted(glob.glob(f"{folder}/*.json")):
        if path.endswith(".meta.json"):
            continue
        name = os.path.basename(path)[:-5]
        with open(path, encoding="utf-8") as f:
            result = AnalysisResult.model_validate_json(f.read())
        reqs = {r.req_id: r for r in result.requirements}
        grouped = {}
        for s in result.suggestions:
            k = kind_name(_value(s.kind))
            text = (getattr(s, "content", "") or "").strip()
            if k and text:
                grouped.setdefault((s.req_id, k), []).append(text)
        for (req_id, k), texts in grouped.items():
            if (name, req_id, k) in rated:
                continue
            if k == "acceptance_criteria":
                suggestion = "\n".join(f"{i}) {t}" for i, t in enumerate(texts, 1))
            else:
                suggestion = texts[0]
            req = reqs.get(req_id)
            span = getattr(req, "source_span", None)
            out[k].setdefault(name, []).append(
                [name, req_id, getattr(req, "text", ""), getattr(span, "quote", ""),
                 k, suggestion, "", "", ""])
    return out


def pick(by_doc, n, rng):
    """Takes n rows, one document at a time, so no single document dominates."""
    docs = list(by_doc)
    rng.shuffle(docs)
    for d in docs:
        rng.shuffle(by_doc[d])
    chosen = []
    while len(chosen) < n and any(by_doc.values()):
        for d in docs:
            if by_doc[d] and len(chosen) < n:
                chosen.append(by_doc[d].pop())
    return chosen


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    rng = random.Random(SEED)
    rated = load_rated()
    print(f"Already rated (excluded): {len(rated)} rows")
    rows = []
    for label, folder in (("tuned", TUNED), ("heldout", HELDOUT)):
        found = collect(folder, rated)
        for kind, by_doc in found.items():
            chosen = pick(by_doc, PER_KIND[label], rng)
            print(f"{label:8} {kind:22} {len(chosen)} rows")
            rows += chosen
    rng.shuffle(rows)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        w.writerows(rows)
    print(f"\nWrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
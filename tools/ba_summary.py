"""Summarise a Business Analyst's ratings of the two review sheets.

From the project root:
    python tools\ba_summary.py
Reads the rated files in data\eval\ratings (CSV or Excel) and prints numbers for the evaluation report.
"""
import csv
import glob
import math
import os
import sys
from collections import defaultdict

FOLDER = "data/eval/ratings"
YES = {"yes", "y", "true", "1", "correct", "real"}
NO = {"no", "n", "false", "0", "incorrect"}


def read_rows(path):
    if path.lower().endswith((".xlsx", ".xlsm")):
        try:
            import openpyxl
        except ImportError:
            sys.exit("Excel file found but openpyxl is missing: run  pip install openpyxl  or save the sheet as CSV.")
        sheet = openpyxl.load_workbook(path, read_only=True, data_only=True).active
        rows = list(sheet.iter_rows(values_only=True))
        head = [str(c or "").strip() for c in rows[0]]
        return [dict(zip(head, ["" if c is None else str(c) for c in r])) for r in rows[1:]]
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def yes_no(value):
    v = str(value or "").strip().lower()
    return True if v in YES else False if v in NO else None


def score(value):
    try:
        n = float(str(value).strip())
    except ValueError:
        return None
    return n if 1 <= n <= 5 else None


def wilson(k, n, z=1.96):
    if n == 0:
        return 0.0, 0.0
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, centre - half), min(1.0, centre + half)


def summarise(rows, yes_col, group_col):
    groups = defaultdict(list)
    for r in rows:
        groups[r.get(group_col, "")].append(r)
    groups["ALL"] = rows
    out = []
    unrated = 0
    for name in sorted(groups, key=lambda g: (g == "ALL", g)):
        yn = [yes_no(r.get(yes_col)) for r in groups[name]]
        sc = [score(r.get("usefulness_1_to_5")) for r in groups[name]]
        answered = [v for v in yn if v is not None]
        scored = [v for v in sc if v is not None]
        if name == "ALL":
            unrated = len(groups[name]) - len(answered)
        k, n = sum(answered), len(answered)
        lo, hi = wilson(k, n)
        out.append((name, len(groups[name]), n, k, (k / n if n else None), (lo, hi),
                    (sum(scored) / len(scored) if scored else None), len(scored)))
    return out, unrated


def pct(x):
    return "n/a" if x is None else f"{100 * x:.0f}%"


def show(title, table, unrated, yes_label):
    print(f"\n## {title}\n")
    print(f"| Kind | Rows | Rated | {yes_label} | 95% range | Avg usefulness (1-5) |")
    print("| --- | --- | --- | --- | --- | --- |")
    for name, rows, n, k, share, (lo, hi), avg, _ in table:
        label = "all rows" if name == "ALL" else (name or "(blank)")
        avg_text = "n/a" if avg is None else f"{avg:.2f}"
        print(f"| {label} | {rows} | {n} | {pct(share)} ({k}/{n}) | {pct(lo)} to {pct(hi)} | {avg_text} |")
    if unrated:
        print(f"\nWarning: {unrated} row(s) have no usable yes/no answer and were left out of the percentages.")


def load_sheets():
    """(issues_path, issue_rows, suggestions_path, suggestion_rows), recognised by column names."""
    found = {"issues": None, "suggestions": None}
    for path in sorted(glob.glob(os.path.join(FOLDER, "*"))):
        if not path.lower().endswith((".csv", ".xlsx", ".xlsm")):
            continue
        rows = read_rows(path)
        if not rows:
            continue
        columns = set(rows[0])
        if "real_issue_yes_no" in columns and found["issues"] is None:
            found["issues"] = (path, rows)
        elif "accurate_yes_no" in columns and found["suggestions"] is None:
            found["suggestions"] = (path, rows)
    return found


def main():
    found = load_sheets()
    if not found["issues"] and not found["suggestions"]:
        sys.exit(f"No rating sheets found in {FOLDER}. Save the two returned files there "
                 f"(they must contain the columns real_issue_yes_no or accurate_yes_no).")
    if found["issues"]:
        path, rows = found["issues"]
        print(f"Issues file: {path}")
        table, unrated = summarise(rows, "real_issue_yes_no", "kind")
        show("Reported issues: how many were real", table, unrated, "Real issue")
    else:
        print("No issues sheet found.")
    if found["suggestions"]:
        path, rows = found["suggestions"]
        print(f"\nSuggestions file: {path}")
        table, unrated = summarise(rows, "accurate_yes_no", "kind")
        show("Suggestions: how many were accurate", table, unrated, "Accurate")
    else:
        print("\nNo suggestions sheet found.")
    print("\nNote: each kind was sampled with an equal quota, so 'all rows' is not weighted by how often "
          "each kind occurs. Use the per-kind rows for conclusions.")


if __name__ == "__main__":
    main()
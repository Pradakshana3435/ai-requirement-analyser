"""Compare two analyses of a document (an earlier version and the current one).

Requirements are matched with the same wording rules as the stable IDs, so a requirement that was
only reworded is reported as 'reworded', not as one removed and one added. Neither result is changed.
"""
import csv
import io
from dataclasses import dataclass, field
from typing import Dict, List, Set

from models import AnalysisResult, ReviewStatus
from stable_ids import assign_stable_ids

UNCHANGED, REWORDED, NEW, REMOVED = "unchanged", "reworded", "new", "removed"
ORDER = {NEW: 0, REWORDED: 1, REMOVED: 2, UNCHANGED: 3}


@dataclass
class ComparedRequirement:
    status: str                      # unchanged | reworded | new | removed
    stable_id: str
    old_req_id: str = ""
    new_req_id: str = ""
    old_text: str = ""
    new_text: str = ""
    issues_added: List[str] = field(default_factory=list)     # kinds that appeared
    issues_resolved: List[str] = field(default_factory=list)  # kinds that disappeared


@dataclass
class Comparison:
    rows: List[ComparedRequirement]

    def count(self, status: str) -> int:
        return sum(1 for r in self.rows if r.status == status)


def _issue_kinds(result: AnalysisResult) -> Dict[str, Set[str]]:
    """{req_id: kinds of the findings (not rejected) that involve it}."""
    out: Dict[str, Set[str]] = {}
    for f in result.findings:
        if f.review_status == ReviewStatus.REJECTED:
            continue
        for rid in f.req_ids:
            out.setdefault(rid, set()).add(f.kind.value)
    return out


def compare_results(old: AnalysisResult, new: AnalysisResult) -> Comparison:
    old = old.model_copy(deep=True)
    new = new.model_copy(deep=True)
    if any(not r.stable_id for r in old.requirements):
        assign_stable_ids(old)                  # sessions saved before IDs existed; otherwise keep their IDs
    assign_stable_ids(new, previous=old)        # reworded requirements inherit the old ID

    old_by_sid = {r.stable_id: r for r in old.requirements}
    new_by_sid = {r.stable_id: r for r in new.requirements}
    old_kinds, new_kinds = _issue_kinds(old), _issue_kinds(new)

    rows: List[ComparedRequirement] = []
    for r in new.requirements:
        before = old_by_sid.get(r.stable_id)
        kinds_now = new_kinds.get(r.req_id, set())
        if before is None:
            rows.append(ComparedRequirement(NEW, r.stable_id, new_req_id=r.req_id, new_text=r.text,
                                            issues_added=sorted(kinds_now)))
            continue
        kinds_before = old_kinds.get(before.req_id, set())
        same = " ".join(before.text.split()) == " ".join(r.text.split())
        rows.append(ComparedRequirement(
            UNCHANGED if same else REWORDED, r.stable_id,
            old_req_id=before.req_id, new_req_id=r.req_id,
            old_text=before.text, new_text=r.text,
            issues_added=sorted(kinds_now - kinds_before),
            issues_resolved=sorted(kinds_before - kinds_now),
        ))
    for r in old.requirements:
        if r.stable_id not in new_by_sid:
            rows.append(ComparedRequirement(REMOVED, r.stable_id, old_req_id=r.req_id, old_text=r.text,
                                            issues_resolved=sorted(old_kinds.get(r.req_id, set()))))
    rows.sort(key=lambda row: ORDER[row.status])   # changes first; sort is stable, so document order is kept
    return Comparison(rows)


COLUMNS = ["status", "stable_id", "old_id", "new_id", "old_text", "new_text", "issues_added", "issues_resolved"]


def to_csv(comparison: Comparison) -> str:
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(COLUMNS)
    for r in comparison.rows:
        writer.writerow([r.status, r.stable_id, r.old_req_id, r.new_req_id, r.old_text, r.new_text,
                         ", ".join(r.issues_added), ", ".join(r.issues_resolved)])
    return buffer.getvalue()
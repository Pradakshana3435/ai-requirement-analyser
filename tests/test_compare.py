import csv
import io

from compare import NEW, REMOVED, REWORDED, UNCHANGED, compare_results, to_csv
from models import (AnalysisResult, Document, Finding, FindingKind, Requirement, ReviewStatus)


def make(*texts, findings=()):
    r = AnalysisResult(
        document=Document(raw_text=" ".join(texts)),
        requirements=[Requirement(req_id=f"REQ-{i + 1:03d}", text=t) for i, t in enumerate(texts)],
    )
    r.findings = [Finding(req_ids=ids, kind=k, reason="x", review_status=s) for ids, k, s in findings]
    return r


P = ReviewStatus.PENDING


def by_status(comparison):
    out = {}
    for row in comparison.rows:
        out.setdefault(row.status, []).append(row)
    return out


def test_unchanged_reworded_new_and_removed():
    old = make("The site must be fast.",
               "Customers must be able to pay by credit card or UPI.",
               "Admins can delete users.")
    new = make("Customers must be able to pay by credit card, UPI or net banking.",
               "The site must be fast.",
               "Reports can be exported as PDF.")
    c = compare_results(old, new)
    s = by_status(c)
    assert (c.count(UNCHANGED), c.count(REWORDED), c.count(NEW), c.count(REMOVED)) == (1, 1, 1, 1)
    assert s[REWORDED][0].old_text.endswith("UPI.") and "net banking" in s[REWORDED][0].new_text
    assert s[REWORDED][0].old_req_id == "REQ-002" and s[REWORDED][0].new_req_id == "REQ-001"
    assert s[REMOVED][0].old_text == "Admins can delete users."
    assert s[NEW][0].new_text == "Reports can be exported as PDF."


def test_changes_are_listed_before_unchanged_rows():
    old = make("Keep this one.", "Old only rule here.")
    new = make("Keep this one.", "A completely different rule.")
    assert [r.status for r in compare_results(old, new).rows][-1] == UNCHANGED


def test_formatting_only_difference_is_unchanged():
    c = compare_results(make("The site must be fast."), make("The  site must be fast."))
    assert c.count(UNCHANGED) == 1 and c.count(REWORDED) == 0


def test_issue_changes_are_reported_for_matched_requirements():
    old = make("The site must be fast.", findings=[(["REQ-001"], FindingKind.AMBIGUOUS, P),
                                                    (["REQ-001"], FindingKind.NON_TESTABLE, P)])
    new = make("The site must be fast.", findings=[(["REQ-001"], FindingKind.AMBIGUOUS, P),
                                                    (["REQ-001"], FindingKind.INCOMPLETE, P)])
    row = compare_results(old, new).rows[0]
    assert row.issues_added == ["incomplete"] and row.issues_resolved == ["non_testable"]


def test_rejected_findings_do_not_count():
    old = make("The site must be fast.", findings=[(["REQ-001"], FindingKind.AMBIGUOUS, ReviewStatus.REJECTED)])
    new = make("The site must be fast.", findings=[(["REQ-001"], FindingKind.AMBIGUOUS, P)])
    assert compare_results(old, new).rows[0].issues_added == ["ambiguous"]


def test_pair_findings_count_for_both_requirements():
    new = make("Backups run daily.", "Backups run weekly.", findings=[(["REQ-001", "REQ-002"], FindingKind.CONFLICT, P)])
    old = make("Backups run daily.", "Backups run weekly.")
    assert [r.issues_added for r in compare_results(old, new).rows] == [["conflict"], ["conflict"]]


def test_new_and_removed_rows_carry_their_issues():
    old = make("Gone rule.", findings=[(["REQ-001"], FindingKind.INCOMPLETE, P)])
    new = make("Brand new unrelated wording.", findings=[(["REQ-001"], FindingKind.AMBIGUOUS, P)])
    s = by_status(compare_results(old, new))
    assert s[NEW][0].issues_added == ["ambiguous"] and s[REMOVED][0].issues_resolved == ["incomplete"]


def test_the_two_results_are_not_modified():
    old, new = make("The site must be fast."), make("The site must be fast.")
    compare_results(old, new)
    assert old.requirements[0].stable_id is None and new.requirements[0].stable_id is None


def test_old_session_with_ids_is_used_as_is():
    old = make("The site must be fast.")
    old.requirements[0].stable_id = "RQ-custom"
    c = compare_results(old, make("The site must be fast."))
    assert c.rows[0].stable_id == "RQ-custom" and c.rows[0].status == UNCHANGED


def test_empty_and_identical_inputs():
    assert compare_results(make(), make()).rows == []
    c = compare_results(make("A rule."), make("A rule."))
    assert [r.status for r in c.rows] == [UNCHANGED]


def test_csv_has_one_row_per_requirement():
    c = compare_results(make("The site must be fast."), make("The site must be fast.", "Users can log in."))
    rows = list(csv.reader(io.StringIO(to_csv(c))))
    assert rows[0][:3] == ["status", "stable_id", "old_id"] and len(rows) == 3
    assert rows[1][0] == "new"
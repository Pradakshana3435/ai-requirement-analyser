import csv
import io

import pytest

from export.jira import COLUMNS, to_jira_csv
from models import (AnalysisResult, Document, Finding, FindingKind, ReqType, Requirement,
                    ReviewStatus, SourceSpan, Suggestion, SuggestionKind)

TEXT = "The site must be fast. Customers can pay by card."


@pytest.fixture
def result():
    doc = Document(filename="shop.txt", raw_text=TEXT)
    r1 = Requirement(req_id="REQ-001", text="The site must be fast.", type=ReqType.NON_FUNCTIONAL,
                     source_span=SourceSpan(doc_id=doc.doc_id, start=0, end=22, quote=TEXT[:22]))
    r2 = Requirement(req_id="REQ-002", text="Customers can pay by card.", type=ReqType.FUNCTIONAL)
    r3 = Requirement(req_id="REQ-003", text="Rejected one.", review_status=ReviewStatus.REJECTED)
    return AnalysisResult(
        document=doc,
        requirements=[r1, r2, r3],
        findings=[
            Finding(req_ids=["REQ-001"], kind=FindingKind.AMBIGUOUS, reason="'fast' is vague"),
            Finding(req_ids=["REQ-001"], kind=FindingKind.NON_TESTABLE, reason="No target",
                    review_status=ReviewStatus.ACCEPTED),
            Finding(req_ids=["REQ-001"], kind=FindingKind.INCOMPLETE, reason="Wrong",
                    review_status=ReviewStatus.REJECTED),
        ],
        suggestions=[
            Suggestion(req_id="REQ-001", kind=SuggestionKind.USER_STORY, content="As a user, I want speed.",
                       review_status=ReviewStatus.ACCEPTED),
            Suggestion(req_id="REQ-001", kind=SuggestionKind.ACCEPTANCE_CRITERIA, content="Given a page, then it loads.",
                       edited_content="Given any page, when opened, then it loads.",
                       review_status=ReviewStatus.EDITED),
            Suggestion(req_id="REQ-001", kind=SuggestionKind.CLARIFICATION_QUESTION, content="How fast?"),
            Suggestion(req_id="REQ-002", kind=SuggestionKind.USER_STORY, content="Unreviewed story."),
        ],
    )


def rows(result):
    return list(csv.DictReader(io.StringIO(to_jira_csv(result))))


def test_header_and_rejected_requirements_are_left_out(result):
    out = rows(result)
    assert list(out[0].keys()) == COLUMNS
    assert [r["Reference ID"] for r in out] == ["REQ-001", "REQ-002"]


def test_only_reviewed_suggestions_are_used(result):
    first, second = rows(result)
    assert first["Summary"] == "As a user, I want speed." and first["Issue Type"] == "Story"
    assert "Given any page, when opened, then it loads." in first["Description"]  # the edited version
    assert "How fast?" not in first["Description"]                                # never reviewed
    assert second["Summary"] == "Customers can pay by card." and second["Issue Type"] == "Task"
    assert "Unreviewed story." not in second["Description"]


def test_findings_are_listed_with_review_state_and_rejected_ones_are_hidden(result):
    description = rows(result)[0]["Description"]
    assert "ambiguous (not yet reviewed): 'fast' is vague" in description
    assert "- non testable: No target" in description
    assert "Wrong" not in description


def test_source_text_labels_and_document_name(result):
    first = rows(result)[0]
    assert 'Source text: "The site must be fast."' in first["Description"]
    assert "Document: shop.txt" in first["Description"]
    assert first["Labels"] == "req-analyser non_functional"


def test_long_summary_is_trimmed_and_multiline_survives(result):
    result.requirements[1].text = "word " * 100
    second = rows(result)[1]
    assert len(second["Summary"]) <= 250 and second["Summary"].endswith("…")
    assert "\n" in rows(result)[0]["Description"]


def test_improved_requirement_replaces_the_text_and_keeps_the_original(result):
    result.suggestions.append(Suggestion(req_id="REQ-002", kind=SuggestionKind.IMPROVED_REQUIREMENT,
                                         content="Customers can pay by credit card or UPI.",
                                         review_status=ReviewStatus.ACCEPTED))
    second = rows(result)[1]
    assert second["Description"].startswith("Customers can pay by credit card or UPI.")
    assert "Original wording: Customers can pay by card." in second["Description"]


def test_empty_result_gives_only_the_header():
    empty = AnalysisResult(document=Document(raw_text="x"))
    assert to_jira_csv(empty).strip().split(",") == COLUMNS
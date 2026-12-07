import pytest

import ui.review_tab as rt
from models import (AnalysisResult, Document, Finding, FindingKind, Requirement, ReviewStatus,
                    Suggestion, SuggestionKind)


@pytest.fixture
def result():
    return AnalysisResult(
        document=Document(raw_text="The site must be fast."),
        requirements=[Requirement(req_id="REQ-001", text="The site must be fast.")],
        findings=[Finding(req_ids=["REQ-001"], kind=FindingKind.AMBIGUOUS, reason="'fast' is vague")],
        suggestions=[Suggestion(req_id="REQ-001", kind=SuggestionKind.USER_STORY, content="As a user, I want speed.")],
    )


@pytest.fixture
def state(monkeypatch, result):
    s = {"result": result, "reviewer": " Asha "}
    monkeypatch.setattr(rt.st, "session_state", s)
    return s


def test_accept_and_reject_are_logged_with_the_reviewer(state, result):
    finding = result.findings[0]
    rt._set_status(finding, "accepted")
    rt._set_status(finding, "rejected")
    rt._set_status(finding, "pending")
    log = result.audit_log
    assert [e.new_status.value for e in log] == ["accepted", "rejected", "pending"]
    assert {e.actor for e in log} == {"Asha"}
    assert finding.review_status == ReviewStatus.PENDING


def test_pressing_the_same_button_twice_logs_once(state, result):
    rt._set_status(result.findings[0], "rejected")
    rt._set_status(result.findings[0], "rejected")
    assert len(result.audit_log) == 1


def test_saving_an_edit_is_logged_with_before_and_after(state, result):
    sug = result.suggestions[0]
    state["sugg-edit"] = "As a shopper, I want fast pages."
    rt._save_edit(sug, "sugg-edit")
    assert sug.review_status == ReviewStatus.EDITED
    event = result.audit_log[0]
    assert (event.before, event.after) == ("As a user, I want speed.", "As a shopper, I want fast pages.")


def test_accepting_an_edited_suggestion_keeps_it_edited_without_a_new_entry(state, result):
    sug = result.suggestions[0]
    state["sugg-edit"] = "As a shopper, I want fast pages."
    rt._save_edit(sug, "sugg-edit")
    rt._set_status(sug, "accepted")
    assert sug.review_status == ReviewStatus.EDITED
    assert len(result.audit_log) == 1


def test_unchanged_or_empty_edit_is_ignored(state, result):
    sug = result.suggestions[0]
    state["a"] = sug.content
    state["b"] = "   "
    rt._save_edit(sug, "a")
    rt._save_edit(sug, "b")
    rt._save_edit(sug, "missing-key")
    assert result.audit_log == [] and sug.review_status == ReviewStatus.PENDING
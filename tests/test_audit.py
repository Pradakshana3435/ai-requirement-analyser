import csv
import io
import json

import pytest

from audit import history_of, set_status, summary_counts, to_csv
from models import (AnalysisResult, Document, Finding, FindingKind, Requirement, ReviewStatus,
                    Suggestion, SuggestionKind)


@pytest.fixture
def result():
    doc = Document(raw_text="The site must be fast.")
    return AnalysisResult(
        document=doc,
        requirements=[Requirement(req_id="REQ-001", text="The site must be fast.")],
        findings=[Finding(req_ids=["REQ-001"], kind=FindingKind.AMBIGUOUS, reason="'fast' is vague")],
        suggestions=[Suggestion(req_id="REQ-001", kind=SuggestionKind.USER_STORY, content="As a user, I want speed.")],
    )


def test_status_change_is_logged(result):
    req = result.requirements[0]
    event = set_status(result, req, ReviewStatus.ACCEPTED, actor="  Asha ")
    assert req.review_status == ReviewStatus.ACCEPTED
    assert len(result.audit_log) == 1
    assert (event.item_type, event.item_id, event.actor) == ("requirement", "REQ-001", "Asha")
    assert (event.old_status, event.new_status) == (ReviewStatus.PENDING, ReviewStatus.ACCEPTED)
    assert event.timestamp.endswith("+00:00")


def test_setting_the_same_status_is_not_logged(result):
    finding = result.findings[0]
    assert set_status(result, finding, ReviewStatus.PENDING) is None
    set_status(result, finding, ReviewStatus.REJECTED)
    assert set_status(result, finding, ReviewStatus.REJECTED) is None
    assert len(result.audit_log) == 1


def test_edit_records_before_and_after(result):
    sug = result.suggestions[0]
    event = set_status(result, sug, ReviewStatus.EDITED, edited_content="As a shopper, I want pages to load fast.")
    assert sug.final_content == "As a shopper, I want pages to load fast."
    assert event.before == "As a user, I want speed."
    assert event.after == "As a shopper, I want pages to load fast."
    # a second edit starts from the edited text
    event2 = set_status(result, sug, ReviewStatus.EDITED, edited_content="As a shopper, I want fast pages.")
    assert event2.before == "As a shopper, I want pages to load fast."
    assert event2.old_status == ReviewStatus.EDITED


def test_editing_with_unchanged_or_empty_text_does_nothing(result):
    sug = result.suggestions[0]
    assert set_status(result, sug, ReviewStatus.PENDING, edited_content=sug.content) is None
    assert set_status(result, sug, ReviewStatus.PENDING, edited_content="   ") is None
    assert result.audit_log == []


def test_undo_to_pending_is_logged_and_history_is_ordered(result):
    req = result.requirements[0]
    set_status(result, req, ReviewStatus.REJECTED)
    set_status(result, req, ReviewStatus.PENDING)
    set_status(result, req, ReviewStatus.ACCEPTED)
    assert [e.new_status.value for e in history_of(result, "REQ-001")] == ["rejected", "pending", "accepted"]
    assert summary_counts(result) == {"rejected": 1, "pending": 1, "accepted": 1}


def test_unknown_item_type_is_refused(result):
    with pytest.raises(TypeError):
        set_status(result, "not an item", ReviewStatus.ACCEPTED)


def test_csv_has_header_and_one_row_per_event(result):
    set_status(result, result.requirements[0], ReviewStatus.ACCEPTED)
    set_status(result, result.suggestions[0], ReviewStatus.EDITED, edited_content='Says "fast", with a comma, ok')
    rows = list(csv.reader(io.StringIO(to_csv(result))))
    assert rows[0][:3] == ["timestamp", "actor", "item_type"]
    assert len(rows) == 3
    assert rows[2][-1] == 'Says "fast", with a comma, ok'


def test_log_survives_a_session_round_trip(result):
    from session_io import from_json, to_json
    set_status(result, result.requirements[0], ReviewStatus.ACCEPTED)
    loaded, _ = from_json(to_json(result))
    assert loaded.audit_log == result.audit_log


def test_old_sessions_without_a_log_still_load(result):
    from session_io import from_json, to_json
    data = json.loads(to_json(result))
    del data["result"]["audit_log"]
    loaded, _ = from_json(json.dumps(data))
    assert loaded.audit_log == []
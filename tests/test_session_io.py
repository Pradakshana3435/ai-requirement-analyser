import json

import pytest

from models import ReviewStatus
from session_io import FORMAT, SessionError, from_json, session_filename, to_json
from tests.test_report import make_result


def test_round_trip_keeps_review_work():
    original = make_result()
    loaded, warnings = from_json(to_json(original))
    assert warnings == []
    assert loaded == original

    # review work survives, whatever order the sample data is in
    def statuses(items):
        return [i.review_status for i in items]

    assert statuses(loaded.requirements) == statuses(original.requirements)
    assert statuses(loaded.findings) == statuses(original.findings)
    assert statuses(loaded.suggestions) == statuses(original.suggestions)
    assert any(s != ReviewStatus.PENDING for s in statuses(loaded.suggestions))

    # edits and the "unsupported" flag survive too
    assert [s.final_content for s in loaded.suggestions] == [s.final_content for s in original.suggestions]
    assert [s.grounded for s in loaded.suggestions] == [s.grounded for s in original.suggestions]
    assert [s.added_terms for s in loaded.suggestions] == [s.added_terms for s in original.suggestions]


def test_plain_analysis_json_is_accepted():
    result = make_result()
    loaded, _ = from_json(result.model_dump_json())
    assert loaded == result


def test_bad_files_give_readable_errors():
    with pytest.raises(SessionError, match="not valid JSON"):
        from_json("{not json")
    with pytest.raises(SessionError, match="not a saved session"):
        from_json("[1, 2, 3]")
    with pytest.raises(SessionError, match="not a saved session"):
        from_json(json.dumps({"hello": "world"}))
    with pytest.raises(SessionError, match="damaged"):
        from_json(json.dumps({"format": FORMAT, "version": 1, "result": {"document": 5}}))


def test_newer_version_is_refused():
    with pytest.raises(SessionError, match="newer version"):
        from_json(json.dumps({"format": FORMAT, "version": 99, "result": {}}))


def test_edited_document_text_gives_a_warning():
    data = json.loads(to_json(make_result()))
    data["result"]["document"]["raw_text"] = "Something else entirely, now much shorter."
    loaded, warnings = from_json(json.dumps(data))
    assert len(loaded.requirements) == 2
    assert warnings and "REQ-001" in warnings[0]


def test_filename_is_safe():
    result = make_result()
    result.document.filename = "data\\samples\\my doc (v2).txt"
    assert session_filename(result) == "my_doc_v2_session.json"
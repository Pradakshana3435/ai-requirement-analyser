import pipeline
from models import Document, Requirement
from stable_ids import assign_stable_ids


def fake_stages(monkeypatch, texts):
    def split(doc):
        reqs = [Requirement(req_id=f"REQ-{i + 1:03d}", text=t) for i, t in enumerate(texts)]
        return reqs, []

    monkeypatch.setattr(pipeline, "split_requirements", split)
    monkeypatch.setattr(pipeline, "classify_requirements", lambda reqs: [])
    monkeypatch.setattr(pipeline, "analyze_quality", lambda doc, reqs: ([], []))
    monkeypatch.setattr(pipeline, "find_duplicates_conflicts", lambda doc, reqs: ([], []))
    monkeypatch.setattr(pipeline, "generate_suggestions", lambda reqs, findings: ([], []))
    monkeypatch.setattr(pipeline, "check_new_facts", lambda reqs, suggestions: [])
    monkeypatch.setattr(pipeline, "summarize", lambda reqs: "summary")


def ids(result):
    return [r.stable_id for r in result.requirements]


def test_every_requirement_gets_a_stable_id(monkeypatch):
    fake_stages(monkeypatch, ["The site must be fast.", "Users can log in."])
    result = pipeline.run_analysis(Document(raw_text="x"))
    assert all(i and i.startswith("RQ-") for i in ids(result))
    assert len(set(ids(result))) == 2


def test_existing_call_style_still_works(monkeypatch):
    fake_stages(monkeypatch, ["Users can log in."])
    result = pipeline.run_analysis(Document(raw_text="x"), progress=lambda name, fraction: None)
    assert result.summary == "summary" and result.requirements[0].stable_id


def test_previous_result_carries_ids_over_to_a_reworded_requirement(monkeypatch):
    fake_stages(monkeypatch, ["Customers must be able to pay by credit card or UPI."])
    old = pipeline.run_analysis(Document(raw_text="v1"))
    fake_stages(monkeypatch, ["Customers must be able to pay by credit card, UPI or net banking."])
    new = pipeline.run_analysis(Document(raw_text="v2"), previous=old)
    assert ids(new) == ids(old)


def test_empty_document_still_returns_cleanly(monkeypatch):
    fake_stages(monkeypatch, [])
    result = pipeline.run_analysis(Document(raw_text=""))
    assert result.requirements == [] and "No requirements" in result.warnings[-1]
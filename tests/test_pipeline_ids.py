import pipeline
from models import Document, Requirement

import pytest


@pytest.fixture(autouse=True)
def no_model(monkeypatch):
    monkeypatch.setattr(pipeline, "split_requirements",
                        lambda doc: ([Requirement(req_id=f"REQ-{i + 1:03d}", text=p.strip() + ".")
                                      for i, p in enumerate(doc.raw_text.split(".")) if p.strip()], []))
    monkeypatch.setattr(pipeline, "classify_requirements", lambda reqs: [])
    monkeypatch.setattr(pipeline, "analyze_quality", lambda doc, reqs: ([], []))
    monkeypatch.setattr(pipeline, "find_duplicates_conflicts", lambda doc, reqs: ([], []))
    monkeypatch.setattr(pipeline, "generate_suggestions", lambda reqs, findings: ([], []))
    monkeypatch.setattr(pipeline, "summarize", lambda reqs: "")
    monkeypatch.setattr(pipeline, "check_new_facts", lambda reqs, suggestions: [])

def test_new_analysis_has_stable_ids():
    result = pipeline.run_analysis(Document(raw_text="The site must be fast. Users can log in."))
    ids = [r.stable_id for r in result.requirements]
    assert len(ids) == 2 and all(i and i.startswith("RQ-") for i in ids) and len(set(ids)) == 2


def test_ids_survive_when_the_requirements_are_reordered():
    a = pipeline.run_analysis(Document(raw_text="The site must be fast. Users can log in."))
    b = pipeline.run_analysis(Document(raw_text="Users can log in. The site must be fast."), previous=a)
    assert [r.stable_id for r in b.requirements] == list(reversed([r.stable_id for r in a.requirements]))


def test_ids_are_assigned_even_if_a_later_stage_fails(monkeypatch):
    def boom(*a, **k):
        raise pipeline.LLMError("rate limit")
    monkeypatch.setattr(pipeline, "analyze_quality", boom)
    result = pipeline.run_analysis(Document(raw_text="The site must be fast."))
    assert result.requirements[0].stable_id
    assert any("Quality analysis failed" in w for w in result.warnings)


def test_no_requirements_is_handled():
    result = pipeline.run_analysis(Document(raw_text="   "))
    assert result.requirements == []
import analysis.quality as quality
from models import Document, FindingKind, Requirement, SourceSpan

TEXT = "The system shall be fast and user-friendly. Accounts lock after 5 failed logins."


def build(monkeypatch, fake_findings):
    doc = Document(raw_text=TEXT)
    r1 = Requirement(req_id="REQ-001", text="The system shall be fast and user-friendly.",
                     source_span=SourceSpan(doc_id=doc.doc_id, start=0, end=43, quote=TEXT[:43]))
    r2 = Requirement(req_id="REQ-002", text="Accounts lock after 5 failed logins.",
                     source_span=SourceSpan(doc_id=doc.doc_id, start=44, end=len(TEXT), quote=TEXT[44:]))
    monkeypatch.setattr(quality, "call_json",
                        lambda *a, **k: quality.QualityResult(findings=fake_findings))
    return doc, [r1, r2]


def item(kind, reason, quote="fast"):
    return quality.FindingItem(req_id="REQ-001", kind=kind, severity="medium", reason=reason, quote=quote)


def test_rule_finding_is_created_without_the_model(monkeypatch):
    monkeypatch.setattr(quality, "USE_RULES", True)
    doc, reqs = build(monkeypatch, [])
    findings, _ = quality.analyze_quality(doc, reqs)
    assert [f.req_ids for f in findings] == [["REQ-001"]]
    f = findings[0]
    assert f.kind == FindingKind.AMBIGUOUS and f.grounded
    assert [e.quote for e in f.evidence] == ["fast", "user-friendly"]
    assert all(doc.span_is_valid(e) for e in f.evidence)


def test_model_ambiguity_is_merged_not_duplicated(monkeypatch):
    monkeypatch.setattr(quality, "USE_RULES", True)
    doc, reqs = build(monkeypatch, [item("ambiguous", "No target given.", quote="fast"),
                                    item("non_testable", "Cannot be tested.")])
    findings, _ = quality.analyze_quality(doc, reqs)
    kinds = [f.kind for f in findings if f.req_ids == ["REQ-001"]]
    assert kinds.count(FindingKind.AMBIGUOUS) == 1 and FindingKind.NON_TESTABLE in kinds
    amb = next(f for f in findings if f.kind == FindingKind.AMBIGUOUS)
    assert "rule-based" in amb.reason and "No target given." in amb.reason
    assert len(amb.evidence) == 2  # the model's quote was already covered


def test_rules_can_be_switched_off(monkeypatch):
    monkeypatch.setattr(quality, "USE_RULES", False)
    doc, reqs = build(monkeypatch, [])
    findings, _ = quality.analyze_quality(doc, reqs)
    assert findings == []
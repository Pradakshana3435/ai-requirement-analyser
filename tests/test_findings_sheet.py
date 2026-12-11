import csv
import io
from types import SimpleNamespace as NS

from eval.metrics import findings_sheet


def kind(v):
    return NS(value=v)


def make_result(n_ambiguous=12):
    reqs = [NS(req_id=f"REQ-{i:03d}", text=f"Requirement {i}.", source_span=NS(quote=f"Quote {i}."))
            for i in range(1, 15)]
    findings = [NS(req_ids=[f"REQ-{i:03d}"], kind=kind("ambiguous"), severity=kind("medium"), reason=f"vague {i}")
                for i in range(1, n_ambiguous + 1)]
    findings.append(NS(req_ids=["REQ-001", "REQ-002"], kind=kind("conflict"), severity=kind("high"), reason="clash"))
    return NS(requirements=reqs, findings=findings, suggestions=[])


def rows(text):
    return list(csv.reader(io.StringIO(text)))


def test_header_and_every_row_carries_the_source():
    out = rows(findings_sheet([("eval_01", make_result())]))
    assert out[0][:4] == ["document", "requirement", "requirement_text", "source_quote"]
    assert out[0][-3:] == ["real_issue_yes_no", "usefulness_1_to_5", "notes"]
    assert all(r[2] and r[3] for r in out[1:])
    assert all(r[-3:] == ["", "", ""] for r in out[1:])


def test_pair_findings_show_both_requirements():
    out = rows(findings_sheet([("eval_01", make_result())]))
    conflict = next(r for r in out[1:] if r[4] == "conflict")
    assert conflict[1] == "REQ-001, REQ-002"
    assert "REQ-001: Requirement 1." in conflict[2] and "REQ-002: Requirement 2." in conflict[2]


def test_every_kind_is_represented_and_the_total_is_capped():
    out = rows(findings_sheet([("eval_01", make_result(12))], max_rows=4))
    kinds = [r[4] for r in out[1:]]
    assert len(kinds) <= 4 and "conflict" in kinds and "ambiguous" in kinds


def test_no_findings_gives_only_the_header():
    empty = NS(requirements=[], findings=[], suggestions=[])
    assert len(rows(findings_sheet([("eval_01", empty)]))) == 1
"""Export reviewed requirements as a CSV that Jira (or any tracker) can import.

Rules, so AI output never enters the tracker unreviewed:
- one row per requirement that was not rejected;
- user stories, improved requirements, acceptance criteria and clarification questions are
  included only if the analyst accepted or edited them;
- findings are listed under "Open issues": confirmed ones, and unreviewed ones marked as such.
"""
import csv
import io
from typing import List

from models import AnalysisResult, ReviewStatus, Suggestion, SuggestionKind

SUMMARY_LIMIT = 250  # Jira's summary field holds 255 characters
COLUMNS = ["Summary", "Issue Type", "Description", "Labels", "Reference ID"]
REVIEWED = (ReviewStatus.ACCEPTED, ReviewStatus.EDITED)


def _one_line(text: str) -> str:
    return " ".join(text.split())


def _summary(text: str) -> str:
    text = _one_line(text)
    return text if len(text) <= SUMMARY_LIMIT else text[: SUMMARY_LIMIT - 1] + "…"


def _reviewed(suggestions: List[Suggestion], req_id: str, kind: SuggestionKind) -> List[str]:
    return [s.final_content.strip() for s in suggestions
            if s.req_id == req_id and s.kind == kind and s.review_status in REVIEWED
            and s.final_content.strip()]


def to_jira_csv(result: AnalysisResult) -> str:
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(COLUMNS)

    for req in result.requirements:
        if req.review_status == ReviewStatus.REJECTED:
            continue

        stories = _reviewed(result.suggestions, req.req_id, SuggestionKind.USER_STORY)
        improved = _reviewed(result.suggestions, req.req_id, SuggestionKind.IMPROVED_REQUIREMENT)
        criteria = _reviewed(result.suggestions, req.req_id, SuggestionKind.ACCEPTANCE_CRITERIA)
        questions = _reviewed(result.suggestions, req.req_id, SuggestionKind.CLARIFICATION_QUESTION)

        parts = [improved[0] if improved else req.text.strip()]
        if improved:
            parts.append(f"Original wording: {req.text.strip()}")
        if criteria:
            parts.append("Acceptance criteria:\n" + "\n".join(criteria))
        if questions:
            parts.append("Questions for the stakeholder:\n" + "\n".join(f"- {q}" for q in questions))

        issues = []
        for f in result.findings:
            if req.req_id not in f.req_ids or f.review_status == ReviewStatus.REJECTED:
                continue
            tag = "" if f.review_status in REVIEWED else " (not yet reviewed)"
            issues.append(f"- {f.kind.value.replace('_', ' ')}{tag}: {f.reason.strip()}")
        if issues:
            parts.append("Open issues:\n" + "\n".join(issues))

        if req.source_span is not None:
            parts.append(f'Source text: "{_one_line(req.source_span.quote)}"')
        parts.append(f"Document: {result.document.filename}")

        labels = ["req-analyser"] + ([req.type.value] if req.type else [])
        writer.writerow([
            _summary(stories[0] if stories else (improved[0] if improved else req.text)),
            "Story" if stories else "Task",
            "\n\n".join(parts),
            " ".join(labels),
            req.req_id,
        ])
    return buffer.getvalue()
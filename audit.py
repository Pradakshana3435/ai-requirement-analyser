"""Audit trail: every accept, edit, reject or reset a reviewer makes is recorded.

The review screen should change an item's status only through set_status(), so the
log can never miss a change.
"""
import csv
import io
from collections import Counter
from datetime import datetime, timezone
from typing import Dict, Optional, Union

from models import AnalysisResult, AuditEvent, Finding, Requirement, ReviewStatus, Suggestion

Item = Union[Requirement, Finding, Suggestion]
LABEL_LENGTH = 120


def _describe(item: Item):
    """(item_type, item_id, label) for any reviewable item."""
    if isinstance(item, Requirement):
        return "requirement", item.req_id, item.text
    if isinstance(item, Finding):
        return "finding", item.finding_id, f"{item.kind.value}: {item.reason}"
    if isinstance(item, Suggestion):
        return "suggestion", item.sugg_id, f"{item.req_id} {item.kind.value}: {item.final_content}"
    raise TypeError(f"Cannot audit a {type(item).__name__}")


def _short(text: str) -> str:
    text = " ".join(text.split())
    return text if len(text) <= LABEL_LENGTH else text[: LABEL_LENGTH - 1] + "…"


def set_status(
    result: AnalysisResult,
    item: Item,
    new_status: ReviewStatus,
    edited_content: Optional[str] = None,
    actor: str = "",
) -> Optional[AuditEvent]:
    """Change an item's review status and log it. Returns the event, or None if nothing changed.

    edited_content applies to suggestions only: it replaces the text and is recorded as before/after.
    """
    item_type, item_id, _ = _describe(item)
    old_status = item.review_status
    before = after = None

    changed = old_status != new_status
    if isinstance(item, Suggestion) and edited_content is not None:
        edited_content = edited_content.strip()
        if edited_content and edited_content != item.final_content:
            before, after = item.final_content, edited_content
            item.edited_content = edited_content
            changed = True
    if not changed:
        return None

    item.review_status = new_status
    event = AuditEvent(
        timestamp=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        item_type=item_type,
        item_id=item_id,
        item_label=_short(_describe(item)[2]),
        old_status=old_status,
        new_status=new_status,
        before=before,
        after=after,
        actor=actor.strip(),
    )
    result.audit_log.append(event)
    return event


def history_of(result: AnalysisResult, item_id: str):
    return [e for e in result.audit_log if e.item_id == item_id]


def summary_counts(result: AnalysisResult) -> Dict[str, int]:
    """How many times each action was taken, for example {'accepted': 5, 'rejected': 2}."""
    return dict(Counter(e.new_status.value for e in result.audit_log))


COLUMNS = ["timestamp", "actor", "item_type", "item_id", "item_label",
           "old_status", "new_status", "before", "after"]


def to_csv(result: AnalysisResult) -> str:
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer)
    writer.writerow(COLUMNS)
    for e in result.audit_log:
        writer.writerow([e.timestamp, e.actor, e.item_type, e.item_id, e.item_label,
                         e.old_status.value, e.new_status.value, e.before or "", e.after or ""])
    return buffer.getvalue()
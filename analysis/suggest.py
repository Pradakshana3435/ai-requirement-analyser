import re
from difflib import SequenceMatcher
from collections import defaultdict
from typing import List, Optional, Tuple
from llm.parallel import map_batches
from pydantic import BaseModel,field_validator
import config
from analysis.pairs import source_text
from llm.client import call_json
from models import Finding, ReqType, Requirement, Suggestion, SuggestionKind

BATCH_SIZE = 5
MAX_ITEMS = 3  # criteria / questions kept per requirement
FLAGGED_ABOVE = 30

TRIVIAL_SIMILARITY = 0.85  # a rewrite this close to the source adds nothing


def _norm(text: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", (text or "").lower()).split())


def _is_trivial_rewrite(source: str, rewrite: str) -> bool:
    """True if the 'improved' requirement is just the source with a comma, synonym or filler added.
    A rewrite that adds a [TBD: ...] placeholder always counts as a real change."""
    if "[TBD" in rewrite:
        return False
    return SequenceMatcher(None, _norm(source), _norm(rewrite)).ratio() >= TRIVIAL_SIMILARITY

SYSTEM_PROMPT = """You are a senior business analyst. For each requirement, produce suggestions that
help a Business Analyst finalise it. You may use ONLY information present in the requirement text.

For each requirement return:
- improved_requirement: ONLY when the requirement's known issues show a real problem (vague wording,
  a missing detail, or no measurable target). The rewrite must resolve that problem: replace vague
  words with a measurable target or put a placeholder such as [TBD: response time limit] where a
  needed value is missing (a number, limit, role, method, deadline). It must keep the same scope: do
  not change what is covered (for example do not turn "date" into "date range") and do not add
  limits, names or conditions that are not in the text. Do NOT just reword: adding a comma, swapping
  a synonym, or adding filler such as "in the system" is not an improvement. If the requirement has
  no known issue, or you cannot improve it without inventing facts, return "".
- user_story: "As a <role>, I want <goal>, so that <benefit>." Only for functional requirements or
  rules that serve a user goal; otherwise "". If the role or benefit is not stated, write
  [role not stated] or [benefit not stated] instead of guessing.
- acceptance_criteria: 1 to 4 items in the form "Given <context>, When <action>, Then <outcome>".
  Rules:
  * Use only things the requirement names. Do not invent screens, buttons, lists, fields, limits,
    radii, states or messages. Refer to them generically ("the system", "the member").
  * Where a criterion needs a value or behaviour the text does not give, write [TBD: ...] instead of
    making one up.
  * Cover every action in the requirement with its own criterion (for example "create and update"
    needs both). Keep the timing the text gives (during versus after).
  * Include one criterion for a failure or edge case (invalid input, nothing found, not allowed,
    unavailable). If the text does not say what should happen, write the outcome as [TBD: ...].
  * Do not just restate the requirement as a criterion. If the requirement is too vague to test,
    return an empty list.
- clarification_questions: 1 to 4 short questions that would resolve the missing or unclear
  information, including the known issues listed for the requirement.

Never add numbers, names, systems, roles, deadlines or technologies that are not in the text.

Return JSON in exactly this shape:
{"suggestions": [{"req_id": "REQ-001", "improved_requirement": "", "user_story": "",
 "acceptance_criteria": [], "clarification_questions": []}]}
"""

def _as_text(item) -> str:
    """Models sometimes return an object instead of a string."""
    if isinstance(item, str):
        return item
    if isinstance(item, dict):
        lower = {str(k).lower(): v for k, v in item.items()}
        if {"given", "when", "then"} <= set(lower):
            return f"Given {lower['given']}, When {lower['when']}, Then {lower['then']}"
        return " ".join(str(v) for v in item.values())
    return str(item)

class SuggItem(BaseModel):
    req_id: str
    improved_requirement: Optional[str] = ""
    user_story: Optional[str] = ""
    acceptance_criteria: Optional[List[str]] = None
    clarification_questions: Optional[List[str]] = None
    @field_validator("acceptance_criteria", "clarification_questions", mode="before")
    @classmethod
    def _to_text_list(cls, value):
        if value is None:
            return value
        if isinstance(value, (str, dict)):
            value = [value]
        return [_as_text(v) for v in value]

class SuggResult(BaseModel):
    suggestions: List[SuggItem]


def _issue_lines(req: Requirement, findings: List[Finding]) -> str:
    lines = []
    for f in findings:
        others = [x for x in f.req_ids if x != req.req_id]
        with_part = f" with {', '.join(others)}" if others else ""
        lines.append(f"  - {f.kind.value}{with_part}: {f.reason}")
    return "\n".join(lines) if lines else "  - none reported"


def _suggest_batch(batch: List[Requirement], findings_by_req) -> Tuple[List[Suggestion], List[str]]:
    suggestions: List[Suggestion] = []
    warnings: List[str] = []
    by_id = {r.req_id: r for r in batch}
    blocks = []
    for r in batch:
        kind = r.type.value if r.type else "unknown"
        blocks.append(
            f"{r.req_id} [{kind}]: {source_text(r)}\n"
            f"  Known issues:\n{_issue_lines(r, findings_by_req[r.req_id])}"
        )
    result = call_json("suggest", SYSTEM_PROMPT, "REQUIREMENTS:\n\n" + "\n\n".join(blocks), SuggResult)

    returned = set()
    for item in result.suggestions:
        req = by_id.get(item.req_id)
        if req is None:
            continue
        returned.add(req.req_id)
        evidence = [req.source_span] if req.source_span else []

        def add(kind: SuggestionKind, content: Optional[str]) -> None:
            content = re.sub(r"^(As) a ([aeiouAEIOU])", r"\1 an \2", (content or "").strip())          
            if content:
                suggestions.append(
                    Suggestion(req_id=req.req_id, kind=kind, content=content, evidence=evidence)
                )

        improved = (item.improved_requirement or "").strip()
        if improved and not _is_trivial_rewrite(source_text(req), improved):
            add(SuggestionKind.IMPROVED_REQUIREMENT, improved)
        add(SuggestionKind.USER_STORY, item.user_story)
        for text in (item.acceptance_criteria or [])[:MAX_ITEMS]:
            add(SuggestionKind.ACCEPTANCE_CRITERIA, text)
        for text in (item.clarification_questions or [])[:MAX_ITEMS]:
            add(SuggestionKind.CLARIFICATION_QUESTION, text)

    for r in batch:
        if r.req_id not in returned:
            warnings.append(f"{r.req_id}: no suggestions returned")
    return suggestions, warnings


def generate_suggestions(
    reqs: List[Requirement], findings: List[Finding]
) -> Tuple[List[Suggestion], List[str]]:
    findings_by_req = defaultdict(list)
    for f in findings:
        for rid in f.req_ids:
            findings_by_req[rid].append(f)

    targets = [r for r in reqs if r.type != ReqType.OPEN_QUESTION]
    if config.SUGGEST_SCOPE == "flagged" and len(targets) > FLAGGED_ABOVE:
        # big document: only requirements that have findings get suggestions
        targets = [r for r in targets if findings_by_req.get(r.req_id)]
    batches = [targets[i:i + BATCH_SIZE] for i in range(0, len(targets), BATCH_SIZE)]

    suggestions: List[Suggestion] = []
    warnings: List[str] = []
    for batch_suggestions, batch_warnings in map_batches(
        lambda b: _suggest_batch(b, findings_by_req), batches
    ):
        suggestions += batch_suggestions
        warnings += batch_warnings
    return suggestions, warnings
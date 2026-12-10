"""Stable requirement IDs.

req_id (REQ-001, REQ-002 ...) is the position in this run and is renumbered every time.
stable_id is derived from the requirement's wording, so the same requirement keeps the same
stable_id in later runs. When a revised document is analysed against an earlier result,
reworded requirements inherit the earlier ID instead of getting a new one.
"""
import hashlib
import re
from difflib import SequenceMatcher
from typing import Dict, List, Optional, Tuple

from models import AnalysisResult, Requirement

PREFIX = "RQ-"
SIMILARITY = 0.8  # how alike two wordings must be to count as the same requirement


def normalise(text: str) -> str:
    """Lower case, no punctuation, single spaces: so tiny formatting changes do not change the ID."""
    text = re.sub(r"[^\w\s]", " ", (text or "").lower())
    return " ".join(text.split())


def _hash_id(text: str) -> str:
    return PREFIX + hashlib.sha1(normalise(text).encode("utf-8")).hexdigest()[:6]


def _unique(base: str, taken: set) -> str:
    candidate, n = base, 1
    while candidate in taken:
        n += 1
        candidate = f"{base}-{n}"
    taken.add(candidate)
    return candidate


def assign_stable_ids(result: AnalysisResult, previous: Optional[AnalysisResult] = None) -> Dict[str, str]:
    """Give every requirement a stable_id. Returns {req_id: how} where how is
    'same' (identical wording as before), 'reworded' (matched an earlier requirement) or 'new'.

    Without `previous`, IDs come from the wording alone. With `previous`, requirements that match an
    earlier one keep its stable_id even if the wording changed.
    """
    taken: set = set()
    how: Dict[str, str] = {}
    reqs = result.requirements
    inherited: Dict[int, Tuple[str, str]] = {}

    if previous is not None:
        inherited = _match_to_previous(reqs, previous.requirements)

    # inherited IDs are reserved first so a new requirement can never take one by accident
    for idx, (sid, _) in inherited.items():
        taken.add(sid)

    for idx, req in enumerate(reqs):
        if idx in inherited:
            req.stable_id, how[req.req_id] = inherited[idx]
        else:
            req.stable_id = _unique(_hash_id(req.text), taken)
            how[req.req_id] = "new"
    return how


def _match_to_previous(new: List[Requirement], old: List[Requirement]) -> Dict[int, Tuple[str, str]]:
    """{index in new: (stable_id, 'same' | 'reworded')}. One-to-one: an old requirement is used once."""
    old = [(i, r) for i, r in enumerate(old) if r.stable_id]
    old_norm = {i: normalise(r.text) for i, r in old}
    new_norm = [normalise(r.text) for r in new]
    used_old: set = set()
    out: Dict[int, Tuple[str, str]] = {}

    # 1. identical wording, in document order
    for j, text in enumerate(new_norm):
        for i, r in old:
            if i not in used_old and old_norm[i] == text:
                used_old.add(i)
                out[j] = (r.stable_id, "same")
                break

    # 2. similar wording, best pairs first
    pairs = []
    for j, text in enumerate(new_norm):
        if j in out:
            continue
        for i, r in old:
            if i in used_old:
                continue
            matcher = SequenceMatcher(None, text, old_norm[i])
            if matcher.real_quick_ratio() < SIMILARITY or matcher.quick_ratio() < SIMILARITY:
                continue
            score = matcher.ratio()
            if score >= SIMILARITY:
                pairs.append((score, j, i))
    for score, j, i in sorted(pairs, reverse=True):
        if j in out or i in used_old:
            continue
        used_old.add(i)
        out[j] = (dict(old)[i].stable_id, "reworded")
    return out
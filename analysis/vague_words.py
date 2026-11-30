"""Rule-based detector for vague wording. No model call, so it is free, fast and repeatable."""
import re
from dataclasses import dataclass
from typing import List

# Conservative on purpose: words that are almost always vague in a requirement.
# Words like "high", "low", "large" are left out because they are often legitimate.
VAGUE_TERMS = [
    "fast", "faster", "quick", "quickly", "slow", "responsive", "efficient", "efficiently",
    "easy", "easily", "easy-to-use", "user-friendly", "user friendly", "intuitive", "simple",
    "seamless", "seamlessly", "flexible", "robust", "scalable", "reliable", "secure",
    "modern", "state-of-the-art", "best-in-class", "optimal", "optimised", "optimized",
    "adequate", "appropriate", "appropriately", "reasonable", "sufficient", "sufficiently",
    "minimal", "minimum amount", "as needed", "as required", "as appropriate",
    "if necessary", "where possible", "where appropriate", "if possible", "when possible",
    "and/or", "etc", "and so on", "and more", "such as",
    "several", "various", "numerous", "some", "many", "a few", "a lot of", "most",
    "periodically", "regularly", "frequently", "occasionally", "soon", "timely",
    "normal", "usual", "standard", "typical",
]

_NUMBER_NEARBY = re.compile(r"^[^.;]{0,30}\d")
_PATTERN = re.compile(
    r"(?<![\w-])(" + "|".join(re.escape(t).replace(r"\ ", r"\s+")
                              for t in sorted(VAGUE_TERMS, key=len, reverse=True)) + r")(?![\w-])",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class VagueHit:
    term: str
    start: int  # offsets inside the text that was searched
    end: int


def find_vague_terms(text: str) -> List[VagueHit]:
    """Vague words in the text. A word followed by a number within 30 characters
    (for example "quickly, within 2 seconds") is treated as measured and skipped."""
    hits: List[VagueHit] = []
    for m in _PATTERN.finditer(text or ""):
        if _NUMBER_NEARBY.match(text[m.end():]):
            continue
        hits.append(VagueHit(term=m.group(1).lower(), start=m.start(1), end=m.end(1)))
    return hits
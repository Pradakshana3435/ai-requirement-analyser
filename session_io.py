"""Save and load an analysis session as a JSON file, so review work survives a browser refresh."""
import json
import re
from datetime import datetime, timezone
from typing import List, Tuple

from pydantic import ValidationError

from models import AnalysisResult

FORMAT = "req-analyser-session"
VERSION = 1


class SessionError(Exception):
    """A saved session could not be read. The message is safe to show to the user."""


def to_json(result: AnalysisResult) -> str:
    payload = {
        "format": FORMAT,
        "version": VERSION,
        "saved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "result": result.model_dump(mode="json"),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def from_json(text: str) -> Tuple[AnalysisResult, List[str]]:
    """Returns (result, warnings). Accepts a saved session or a plain analysis.json."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise SessionError("This file is not valid JSON.") from exc
    if not isinstance(data, dict):
        raise SessionError("This is not a saved session file.")

    if data.get("format") == FORMAT:
        if not isinstance(data.get("version"), int) or data["version"] > VERSION:
            raise SessionError("This session was saved by a newer version of the app.")
        body = data.get("result")
    elif "document" in data and "requirements" in data:
        body = data  # a plain analysis.json written by run_pipeline.py
    else:
        raise SessionError("This is not a saved session file.")

    try:
        result = AnalysisResult.model_validate(body)
    except ValidationError as exc:
        raise SessionError("The session file is damaged or incompatible with this version.") from exc

    warnings: List[str] = []
    bad = [r.req_id for r in result.requirements
           if r.source_span is not None and not result.document.span_is_valid(r.source_span)]
    if bad:
        warnings.append(
            f"{len(bad)} requirement(s) no longer match the stored document text "
            f"({', '.join(bad[:5])}{'...' if len(bad) > 5 else ''}). The file may have been edited."
        )
    return result, warnings


def session_filename(result: AnalysisResult) -> str:
    name = (result.document.filename or "analysis").replace("\\", "/").rsplit("/", 1)[-1]
    base = name.rsplit(".", 1)[0] if "." in name else name
    base = re.sub(r"[^A-Za-z0-9_.-]+", "_", base).strip("_") or "analysis"
    return f"{base}_session.json"
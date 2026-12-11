# AI Requirement Analyser

![tests](https://github.com/Pradakshana3435/ai-requirement-analyser/actions/workflows/tests.yml/badge.svg)

A proof of concept that helps Business Analysts turn unstructured business requirements into
clear, structured and reviewable requirements. It classifies requirements, finds ambiguous,
incomplete, duplicate, conflicting and non-testable ones, and suggests improved requirements,
user stories, Given/When/Then acceptance criteria and clarification questions. Every item is linked
to the exact source text, flagged if it adds facts the source does not contain, and left for the
analyst to accept, edit or reject. Results export to Word, CSV, Markdown and a tracker (Jira) CSV.

The tool only suggests. A Business Analyst makes every decision.

## Features

**Analysis**
- Input: pasted text, or PDF, DOCX and TXT files (text-based PDFs only; scanned PDFs are not supported).
- Splits the text into individual requirements, each linked to its source quote.
- Classifies each into 7 types: functional, non functional, business rule, constraint, assumption,
  dependency, open question.
- Finds ambiguous, incomplete, duplicate, conflicting and non-testable requirements.
- A rule-based check for vague wording (for example "fast", "user-friendly", "as needed") runs
  before the model, with no model cost. Its findings are merged with the model's, so a requirement
  is not flagged twice. Set `VAGUE_RULES=0` to turn it off.
- Suggests improved requirements, user stories, acceptance criteria and clarification questions.
  Missing details become `[TBD: ...]` placeholders instead of invented values.
- Checks suggestions for numbers, terms and named systems that are not in the source and marks them
  "Unsupported".

**Review and traceability**
- Review step: accept, edit or reject each item; edited text is kept next to the AI text.
- Audit trail: every accept, edit, reject and reset is logged with time, optional reviewer name and,
  for edits, the text before and after. Download it as CSV from the Report tab.
- Save and load a session as a JSON file, including all review work and the audit log.
- Stable requirement IDs (`RQ-xxxxxx`) that stay the same when a requirement moves in the document.
- Version compare: upload an earlier saved session on the Report tab to see which requirements are
  unchanged, reworded, new or removed, and which issue types appeared or were resolved.

**Output**
- Report: summary, inventory, findings, suggestions, traceability and review status as Word (.docx),
  CSV and Markdown. Rejected items go to an appendix; unreviewed items are labelled as such.
- Tracker export: a CSV for Jira or similar tools. Only accepted or edited suggestions are included,
  and rejected requirements are left out.

## Requirements

- Python 3.11 or newer (tested on 3.12 in CI and Docker)
- A Groq API key (free tier is enough for trials, but is rate limited)

## Setup (Windows)

```bat
cd req-analyser
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
```

In PowerShell, activate with `.venv\Scripts\Activate.ps1`. If scripts are blocked, run
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or use the cmd activation above.

Create a file named `.env` in the project root (never commit it, never share it):

```text
LLM_PROVIDER=groq
GROQ_API_KEY=your_key_here
GROQ_MODEL=openai/gpt-oss-120b
MAX_UPLOAD_MB=10
MAX_PARALLEL=2
```

Optional settings:

| Setting | Purpose |
| --- | --- |
| `GROQ_MODEL_CLASSIFY`, `_SUMMARY`, `_NEWFACTS`, `_PAIRS`, `_SUGGEST` | Use a different (for example cheaper) model for one stage |
| `MAX_PARALLEL` | Number of model calls run at once. Raise it only if your key allows more requests per minute |
| `SUGGEST_SCOPE` | `flagged` (default) generates suggestions only for flagged requirements in large documents |
| `MAX_UPLOAD_MB` | Largest accepted upload |
| `VAGUE_RULES` | Set to `0` to turn off the rule-based vague-wording check |

Set `PYTHONUTF8=1` if the console shows encoding errors on Windows.

## Run the app

```bat
.venv\Scripts\activate.bat
streamlit run app.py
```

Open the address shown (usually http://localhost:8501) and follow the four steps: **1. Input**,
**2. Inventory**, **3. Review**, **4. Report**. See `docs/USER_GUIDE.md`. Refreshing the browser
clears your work, so use **Save session** in the sidebar before closing the tab and **Load a saved
session** to continue later.

## Run with Docker

Needs Docker Desktop (on Windows it also needs WSL 2).

1. Create a `.env` file as above. In a Docker env file do not put quotes around values.
2. Build and run:

```bat
docker build -t req-analyser .
docker run --rm -p 8501:8501 --env-file .env req-analyser
```

3. Open http://localhost:8501.

Or use `docker compose up --build`. The key is passed in when the container starts and is never
stored in the image (`.dockerignore` keeps `.env`, `.cache` and `output` out of it).

## Run from the command line

```bat
python run_pipeline.py data\samples\sample_01.txt
```

This prints a summary and saves `output\analysis.json`, which the app can load as a session.

## Tests

```bat
python -m pytest -q
```

The tests do not call the model. They also run on every push through GitHub Actions
(`.github/workflows/tests.yml`). Manual test cases are in `docs/TEST_CASES.md`.

## Evaluation

The project includes 22 synthetic documents with gold labels (`data/eval`) and 5 held-out documents
(`data/heldout`).

```bat
python tools\validate_gold.py                    (check the gold files)
python -m eval.run_eval                          (run all 22 documents; resumes if interrupted)
python -m eval.run_eval --data data/heldout      (run the held-out set)
python -m eval.run_eval --score-only             (rebuild the report from saved results)
python -m eval.run_eval --tag name               (write results to a separate folder to compare variants)
python tools\rating_summary.py                   (adjusted precision from the rated unmatched findings)
```

Reports are written to `output/eval/report.md` and `output/heldout/report.md`. A sheet for rating
suggestion usefulness by hand is written to `review_sheet.csv` next to each report. Results and
limitations are described in `docs/EVALUATION_REPORT.md`.

## Project layout

```text
app.py                  Streamlit app (radio navigation: Input, Inventory, Review, Report)
pipeline.py             Runs all analysis stages
config.py, models.py    Settings and data models
session_io.py           Save and load a session as JSON
audit.py                Audit trail: logs every review action, CSV export
stable_ids.py           Stable requirement IDs and matching across versions
compare.py              Compares two analyses (unchanged, reworded, new, removed)
ingest/                 Text extraction and requirement splitting
analysis/               Classification, quality, vague-word rules, duplicates and conflicts,
                        suggestions, summary
validate/               Source-quote grounding and the new-fact check
llm/                    Model client (retries, caching, rate-limit handling) and parallel helper
export/                 Word, CSV and Markdown report builders; Jira/tracker CSV
ui/                     Input, Inventory, Review, Report tabs and the session panel
eval/                   Scoring and evaluation runner
tools/                  Dataset builder, gold-file validator, rating summary
data/                   Samples, evaluation set and held-out set
docs/                   User guide, test cases, evaluation report
tests/                  Automated tests
Dockerfile, docker-compose.yml, .dockerignore   Container setup
.github/workflows/      Test workflow
```

## Known limitations

- Scanned (image-only) PDFs are not supported; there is no OCR.
- Conflicts between requirements that share very little wording can be missed.
- Short requirements that lack a detail are caught less reliably than vague wording, and
  "incomplete" findings are over-reported, especially for dependency statements.
- The free API tier limits requests per minute and per day, so large documents can be slow.
- Work is not saved automatically; use Save session.
- User-story benefits ("so that ...") are the model's inference and are not checked against the source.
- Version compare matches requirements by wording similarity. The model splits text, so two runs on
  the same document can split a sentence slightly differently, which then appears as a change.
- The audit trail records actions inside the app session and the saved file; it is not tamper-proof
  and is not stored on a server.

## Security and data

- Keep `.env`, `.cache/` and `output/` out of version control. Never paste API keys into chat or commands.
- Document text is sent to the configured AI provider. Use synthetic or sanitised documents unless
  your organisation allows otherwise.
- A saved session file contains the full document text. Keep it as private as the document itself.
# Test Cases

Automated tests run with `python -m pytest -q` (161 tests at the time of writing; none of
them call the AI model). Manual tests follow.

## Automated coverage

| Area | Test file | What it checks |
| --- | --- | --- |
| Data models | test_models.py | Enums, spans, final text of edited suggestions |
| Extraction | test_extract.py | TXT, DOCX, PDF, empty and oversized files, pasted text |
| LLM client | test_llm_client.py | JSON parsing, retries, caching, failure handling |
| Splitting | test_split.py | Quotes mapped to real offsets, tolerant matching |
| Classification | test_classify.py | Type assignment, invalid labels |
| Quality | test_quality.py | Ambiguity, incompleteness, non testable findings |
| Vague words | test_vague_words.py | Fixed word list finds vague wording; merged with model findings |
| Duplicates and conflicts | test_pairs.py | Shortlisting, judging, evidence |
| Suggestions | test_suggest.py | Four suggestion kinds, scope limits |
| Rewrite filter | test_suggest_rewrite_filter.py | Cosmetic rewrites are dropped, real rewrites and [TBD] rewrites are kept |
| New facts | test_new_facts.py | Numbers and terms not in the source are flagged |
| Pipeline | test_pipeline.py | Stage order, progress, failure becomes a warning |
| Pipeline IDs | test_pipeline_ids.py | Requirement and finding IDs are assigned and unique |
| Stable IDs in pipeline | test_pipeline_stable_ids.py | Stable IDs assigned in the pipeline; previous result is passed through |
| Stable IDs | test_stable_ids.py | Same wording keeps its ID, similar wording is "reworded", duplicates get -2, -3 |
| Session save and load | test_session_io.py | Round trip keeps statuses, edits and audit log; invalid files are rejected |
| Audit trail | test_audit.py | Every status change is logged with actor and before/after text; CSV output |
| Version compare | test_compare.py | Unchanged, reworded, new and removed; issues added or resolved |
| Jira export | test_jira_export.py | Rejected items left out, only accepted or edited suggestions, columns |
| UI | test_ui.py | Input, Inventory, Review paging, Report tabs |
| Export | test_report.py | Section order, status labels, DOCX, CSV, Markdown |
| Evaluation | test_eval.py | Metrics and gold dataset consistency |
| BA rating sheets | test_findings_sheet.py | Findings sheet columns, sampling by issue kind, requirement text and source quote |

## Manual test cases

| ID | Scenario | Steps | Expected result | Result |
| --- | --- | --- | --- | --- |
| M-01 | Paste text | Paste sample_01 text, Analyse | 13 requirements, findings for the vague, duplicate and conflicting lines | pass |
| M-02 | Upload PDF | Upload data/samples/spec.pdf | Requirements listed, each with a source quote | pass |
| M-03 | Upload DOCX | Upload a Word file | Same as M-02 | pass |
| M-04 | Unsupported file | Upload a .png | Clear error message, app keeps working | pass |
| M-05 | Empty input | Press Analyse with no text | Message asking for input | pass |
| M-06 | Oversized file | Upload a file above the limit | Rejected with the size limit shown | pass |
| M-07 | Accept item | Accept a suggestion | Status shows Accepted; report counts update | pass |
| M-08 | Edit item | Edit a suggestion text | Report shows the edited text and status Edited | pass |
| M-09 | Reject item | Reject a finding | Missing from main report sections; present in appendix | pass |
| M-10 | Unsupported fact | Find a suggestion with an added number | Flagged Unsupported with the added term | pass |
| M-11 | Traceability | Pick a requirement | Source quote, findings and suggestions are linked | pass |
| M-12 | Export | Download DOCX, CSV, Markdown | Files open; CSV has one row per requirement | pass |
| M-13 | Provider failure | Use an invalid key | Readable error, no crash | pass |
| M-14 | Rate limit | Run a large PDF on a low limit key | Waits and retries, or reports a warning | pass |
| M-15 | Start over | Press Start over | Inputs and results cleared | pass |
| M-16 | Save session | Analyse, accept two items, click Save session | A JSON file downloads | not run |
| M-17 | Load session | Press Start over, load the file from M-16 | App opens on Review; the two accepted items still show Accepted; no AI call is made | not run |
| M-18 | Load invalid file | Choose a .txt or other non-session file in the session panel | Red error message; current work unchanged | not run |
| M-19 | Reviewer name in audit log | Type a name in Reviewer name, reject one finding, open the audit log on the Report step | One entry with the time, that name, the item, and the old and new status | not run |
| M-20 | Audit log download | Click the audit log download button | CSV opens; one row per action; edited items show text before and after | not run |
| M-21 | Audit log survives save and load | Save the session from M-19, start over, load it | The same audit entries appear on the Report step | not run |
| M-22 | Jira export | Accept one suggestion, edit one, reject one, leave one pending; reject one requirement; download the tracker CSV | Rejected requirement absent; only the accepted and edited suggestions present; open findings listed as Open issues; columns Summary, Issue Type, Description, Labels, Reference ID | not run |
| M-23 | Stable IDs | Open Inventory | Every requirement has an ID like RQ-xxxxxx; identical requirements get -2, -3 | not run |
| M-24 | Stable IDs after reordering | Analyse a document, then analyse it again with two paragraphs swapped | The same requirements keep the same Stable ID | not run |
| M-25 | Version compare | Save the session for version 1. Edit the document: reword one requirement slightly, delete one, add one. Analyse it, then upload the version 1 session under Compare with an earlier version | One Reworded, one Removed, one New, the rest Unchanged; the CSV downloads | not run |
| M-26 | Compare with invalid file | Upload a non-session file in the compare box | Clear error; the report is unaffected | not run |
| M-27 | Run in Docker | Start Docker Desktop, run `docker compose up --build`, open http://localhost:8501, analyse a sample | App opens and analyses; `.env` is not inside the image | not run |
| M-28 | Vague-word rule | Analyse text containing "the system should be fast and user friendly" | A finding starting with "Vague wording (rule-based)" appears | not run |
| M-29 | No cosmetic rewrites | Analyse a clear, specific requirement | No Improved requirement is shown for it (the other suggestion kinds can still appear) | not run |
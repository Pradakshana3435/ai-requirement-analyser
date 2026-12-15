# AI Requirement Analyser: User Guide

For Business Analysts. The tool turns unstructured requirement text into structured,
reviewable requirements. It suggests; **you decide**.

## 1. Start the app

There are two ways. Use whichever is easier on your machine.

**Option A: Python**

1. Open Command Prompt and go to the project folder.
2. Run `.venv\Scripts\activate.bat`, then `streamlit run app.py`.
3. Open the Local URL shown (for example http://localhost:8501).

**Option B: Docker** (nothing else to install except Docker Desktop)

1. Start Docker Desktop and wait until it says it is running.
2. In the project folder, make sure the `.env` file contains `GROQ_API_KEY=your-key`
   (no quotes around the value).
3. Run `docker compose up --build`, then open http://localhost:8501.
4. Press Ctrl+C in the same window to stop the app.

## 2. The four steps

Use the step selector at the top of the page. Your work is kept while the app is open.
Refreshing the browser clears it, so download your report or save your session before you
close the tab.

### Step 1: Input
- Paste text, or upload a PDF, DOCX or TXT file (maximum size is shown on the page).
- Press **Analyse**. The progress bar shows each stage. Large documents take longer.
- Scanned PDFs (images of text) are not supported. Use a text PDF or paste the text.
- Warnings appear after analysis. A warning such as "not checked by the model" means that
  one stage could not finish; the rest of the results are still valid.

### Step 2: Inventory
- Every requirement found, with its type, its **Stable ID** and the exact source text.
- Types: functional, non functional, business rule, constraint, assumption,
  dependency, open question.
- The Stable ID (for example `RQ-3f9a1c`) is built from the wording of the requirement.
  It stays the same if the requirement moves to a different position in the document, so
  you can use it in trackers and emails. If the wording changes, the ID changes (see
  section 6). If two requirements are worded identically, the second gets `-2`, the third
  `-3`, and so on.
- If a requirement was split or typed wrongly, note it for your review; edits to the
  requirement text are made in your source document.

### Step 3: Review
Findings (problems the tool found) and Suggestions (improved requirements, user stories,
acceptance criteria, clarification questions) are listed 10 per page.

| Action | Meaning |
| --- | --- |
| Accept | You agree with the item. |
| Edit | You change the wording; your version is what appears in the report. |
| Reject | You disagree. The item moves to the report appendix. |
| Pending | Not reviewed yet. The report says so. |

Every action you take is recorded in the audit trail (section 4). If you want your name
on those entries, type it in the **Reviewer name** box in the sidebar before you start.

**Unsupported flag.** A suggestion marked unsupported introduces a number, name or
term that is not in your source text. Do not accept it unless you confirm the fact. A
`[TBD: ...]` marker means the tool is asking you for missing information instead of
guessing.

**Improved requirements are shown only when needed.** If a requirement has no problem, the
tool does not rewrite it. If a rewrite would only change a word or a comma, it is left out
too. A missing improved requirement therefore means the original is fine as written.

**Severity** (low, medium, high) shows how serious a finding is. Start with high.

### Step 4: Report
- Shows how many items are accepted, edited, rejected and not yet reviewed.
- Download **Word (.docx)** for sharing, **Excel/CSV** for tracking (one row per
  requirement), or **Markdown** for wikis.
- Download the **Jira / tracker CSV** to import the reviewed items into a tracker
  (section 5).
- Sections: Summary, Inventory, Quality Findings, Improved Requirements, User Stories,
  Acceptance Criteria, Clarification Questions, Traceability, Review Status, and an
  appendix of rejected items.
- Below the report you will find the **audit log** (section 4) and **Compare with an
  earlier version** (section 6).

## 3. Saving your work

Your review (accepted, edited and rejected items) can be saved to a file and loaded later,
so you can stop and continue without running the analysis again.

- **Save session**: in the sidebar session panel, click **Save session**. A JSON file is
  downloaded. It contains the document text, all findings and suggestions, your review
  status and edits, and the audit log. Keep it somewhere safe; it contains your document
  text, so treat it as confidential if the document is.
- **Load a session**: in the same panel, choose a saved file. The app opens on **3. Review**
  with your statuses and edits restored. Nothing is sent to the AI provider when you load.
- **Start over**: clears the current work. Save first if you want to keep it.
- If you choose a file that is not a session file, a red error message is shown and your
  current work is not changed.
- Refreshing the browser clears the app. Saved files are not affected.

## 4. Audit trail

The audit trail is a record of who did what during the review. Every time you accept,
edit, reject or reset an item, the app logs:

- the time,
- the reviewer name (from the sidebar box; blank if you left it empty),
- which item it was,
- the old and new status,
- for edits, the text before and after.

Where to find it: on the **Report** step, in the audit log section. Use the download
button there to get it as a CSV file, for example to attach to a sign-off. The log is also
stored inside your saved session file, so it comes back when you load the session.

Please note: the log shows what happened in the app. It is not tamper-proof. Someone
could edit a saved session file by hand.

## 5. Exporting to Jira or another tracker

On the **Report** step, use the Jira / tracker CSV button. The file has these columns:
Summary, Issue Type, Description, Labels and Reference ID.

- Rejected requirements are left out.
- Only suggestions you **accepted or edited** are included. Pending and rejected
  suggestions are not.
- Findings that are still open are listed as "Open issues" so nothing is lost.
- The Reference ID lets you trace each row back to its requirement.

In Jira, use the CSV import (Settings, System, External System Import, CSV) and map the
columns to the fields you want. Review the first few rows in the preview before you import.

## 6. Comparing two versions of a document

Use this when the requirements document has been revised and you want to know what
changed.

1. Analyse the older version and save the session (section 3). You can do this at any time.
2. Analyse the newer version, or load its saved session.
3. On the **Report** step, open **Compare with an earlier version** and upload the older
   session file.

The result lists each requirement as:

| Status | Meaning |
| --- | --- |
| Unchanged | Same wording in both versions. |
| Reworded | Very similar wording (at least 80% alike); treated as the same requirement. |
| New | Only in the newer version. |
| Removed | Only in the older version. |

For requirements present in both versions it also shows which problem types were added or
resolved. Findings you rejected are ignored. You can download the comparison as a CSV.

Please note: the comparison depends on how the tool splits each document into
requirements. A heavy rewrite can make a changed requirement show up as one Removed and
one New. Check those rows by hand.

## 7. What the findings mean

- **Ambiguous**: vague words such as "fast", "user friendly", "as needed". A fixed word list
  also checks for common vague words; those findings start with "Vague wording (rule-based)".
- **Incomplete**: key information is missing (who, how much, when, what happens on failure).
  This is the finding type most often over-reported, so read these with extra care.
- **Duplicate**: two requirements say the same thing.
- **Conflict**: two requirements cannot both be true (for example 2 days vs 5 days).
- **Non testable**: no measurable pass or fail condition exists.

## 8. Good practice

- The tool can miss issues, especially conflicts between requirements that share few
  words. Treat it as a second reader, not a replacement for your judgement.
- Check every suggestion against the source quote shown next to it.
- Acceptance criteria are the weakest suggestion type. Check that each one only uses
  things your requirement names, that it covers every action in the requirement, and that
  it has a failure case.
- Do not upload confidential documents unless your organisation allows sending the text
  to the AI provider. Use sanitised text for trials.
- Keep your API key in the `.env` file only. Never share it, and never paste it into a
  chat or an email.

## 9. Troubleshooting

| Problem | What to do |
| --- | --- |
| "Rate limit" waits or slow analysis | The AI provider limits requests. Wait, or use a key with higher limits. |
| Some requirements have no suggestions after a long run | The daily limit of the free plan may have been reached. Wait until it resets and analyse again. |
| Analysis failed with an API error | Check `.env` for a valid key and model name. |
| A requirement is missing | Check the quote in the source; report it as a splitting error. |
| Report buttons do nothing | Run an analysis first on the Input step. |
| Lost my work after refreshing the browser | Load your saved session file from the sidebar. If you did not save one, run the analysis again. |
| No history in the audit log | Nothing has been accepted, edited or rejected yet. |
| Compare shows many New and Removed rows | The two documents may be very different, or requirements were heavily reworded. Check those rows by hand. |
| `docker` is not recognised, or "cannot connect to the Docker API" | Start Docker Desktop and wait until it is running. Open a new Command Prompt window. |
| Docker app starts but analysis fails | Check that `.env` has `GROQ_API_KEY=...` with no quotes, then run `docker compose up --build` again. |
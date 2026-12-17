# Evaluation Report: AI Requirement Analyser (PoC)

Status: draft. Items marked **[TO FILL]** need a manual step (see section 8).

## 1. Purpose

Measure how well the analyser turns unstructured requirement text into structured,
reviewable output, and where it still fails.

## 2. Method

- **Dataset:** 22 synthetic requirement documents from 22 business domains (library, banking,
  ticketing, payroll and others), 8 to 9 requirements each, in three layouts (numbered lines,
  bullets, prose). Files: `data/eval/docs`.
- **Gold labels:** `data/eval/gold`. For every document: the correct requirements (181 in total),
  their type (7 types), and 89 planted issues: 30 ambiguous, 22 incomplete, 20 non-testable,
  12 conflicts, 5 duplicates. Labels were written by the project author.
- **Held-out set:** 5 further documents (60 requirements, 25 planted issues) in `data/heldout`,
  written after the prompts were tuned and never used for tuning. They are messier than the main
  set: an email, meeting notes, flowing paragraphs, sentences containing two requirements, and
  informal bullets. They were written by the AI assistant that helped build the tool, not by an
  independent human, which limits how independent the test is.
- **Run:** `python -m eval.run_eval` runs the full pipeline on each document and scores it
  against the gold labels. Matching of requirements uses overlap of source offsets, with a
  text-similarity fallback. A planted issue counts as found when the analyser reports the same
  kind on the same requirement (both requirements for duplicates and conflicts).
- **Model:** Groq free tier, `openai/gpt-oss-120b` (main) and `openai/gpt-oss-20b` (per-stage
  override for several stages).

## 3. Results

| Measure | Result |
| --- | --- |
| Requirement splitting (precision / recall / F1) | 100% / 100% / 100% |
| Type accuracy (7 types) | 93.4% |
| Issue detection overall (precision / recall / F1) | 64.8% / 88.8% / 74.9% |
| Requirements with a valid source span | 100% |
| Findings grounded in the source text | 100% |
| Suggestions flagged as unsupported by the new-fact check | 16.3% (see note) |

Per issue kind:

| Issue | Gold | Predicted | Precision | Recall | F1 |
| --- | --- | --- | --- | --- | --- |
| ambiguous | 30 | 41 | 68.3% | 93.3% | 78.9% |
| incomplete | 22 | 32 | 50.0% | 72.7% | 59.3% |
| duplicate | 5 | 3 | 100.0% | 60.0% | 75.0% |
| conflict | 12 | 13 | 92.3% | 100.0% | 96.0% |
| non-testable | 20 | 33 | 60.6% | 100.0% | 75.5% |

Type confusions (gold, then predicted): 5 constraints were called business rules, 3 functional
requirements were called business rules, 2 business rules were called functional. All 9
assumptions, 7 open questions and 30 non-functional requirements were typed correctly.

**Notes on the numbers**

- **Precision is understated.** A finding counts as correct only if it matches a planted issue.
  Many unmatched findings are genuine gaps that were not planted, for example "encryption
  algorithm not specified". The author judged all 43 unmatched findings: 29 (67%) were valid, which gives an **adjusted
  precision of about 88.5%** (raw 64.8%). These judgements were made by the author, so they are
  subjective and not independent; a Business Analyst's rating would be stronger.
  The ratings are in `data/eval/ratings/unmatched_rated.csv` and the figure is reproduced with
  `python tools\rating_summary.py`.
- **Unsupported rate.** Includes suggestions the new-fact check could not run on (after rate-limit
  failures), which are conservatively left as unsupported. Pipeline warnings: 5.
- **Speed.** Average 25.3 s per document on the free tier. This is not a cold-cache benchmark:
  some stages were served from cache, and many calls waited on rate limits. A clean timing needs
  a higher-limit key.

## 3b. Held-out results (5 unseen documents)

| Measure | 22 tuned documents | 5 held-out documents |
| --- | --- | --- |
| Requirement splitting, precision / recall | 100% / 100% | 100% / 98.3% |
| Type accuracy | 93.4% | 89.8% |
| Issue recall, overall | 88.8% | 96.0% |
| Issue precision, overall | 64.8% | 58.5% |
| Incomplete precision | 50.0% | 26.7% |
| Conflict precision / recall | 92.3% / 100% | 83.3% / 100% |
| Duplicate recall | 60.0% | 100% |
| Findings and spans grounded in the text | 100% | 100% |
| Suggestions flagged unsupported | 16.3% | 14.6% |
| Pipeline warnings | 5 | 0 |
| Average seconds per document (free tier, uncached) | 25.3 (partly cached) | 76.5 |

How to read this:

- **No sign of overfitting to the tuned set.** Splitting, grounding, conflict detection and the
  unsupported rate are about the same on unseen text. Type accuracy fell 3.6 points, which is
  within what five documents can produce.
- **Recall is high but the sample is small.** 24 of 25 planted issues were found; with 25 issues
  the true rate could plausibly lie anywhere from about 80% to 99%.
- **The one splitting miss** was a sentence that held two requirements ("fill the application form
  online and save it as a draft before submitting"), which the tool kept as one requirement.
- **"Incomplete" is the main precision problem.** The tool reported 15 incomplete findings against
  5 planted; many are plausible but over-reported, especially on dependency statements.
- **Speed.** All calls on this run were uncached, but the free tier limits requests, so 7 to 104 s
  per document mostly reflects rate-limit waits.
## 3c. Vague-word rule detector (measured)

A rule-based detector (`analysis/vague_words.py`, switch `VAGUE_RULES`, default on) flags
vague words such as "fast" and "user-friendly" and merges them into the model's "ambiguous"
finding for the same requirement. It was measured by running the same code with the rules off
(`VAGUE_RULES=0`) and on, each into its own results folder, on the same cached model output.

| Set | Rules | Ambiguous predicted | Ambiguous precision | Ambiguous recall | Overall precision / recall |
| --- | --- | --- | --- | --- | --- |
| 22 tuned documents | off | 39 | 71.8% | 93.3% | 59.3% / 89.9% |
| 22 tuned documents | on | 40 | 70.0% | 93.3% | 58.8% / 89.9% |
| 5 held-out documents | off | 15 | 46.7% | 100.0% | 44.0% / 88.0% |
| 5 held-out documents | on | 15 | 46.7% | 100.0% | 44.0% / 88.0% |

**Result: no measurable benefit.** On the tuned set the rules added one extra ambiguous finding,
which was a false positive (precision -1.8 points). On the held-out set the results were
identical. The model already catches almost all planted vague wording (recall 93.3% and 100%),
so there was little for the rules to add. The detector is kept because it is deterministic and
free, and it does not reduce recall, but no accuracy gain is claimed for it. The word list was
not changed after seeing these results.

**Caveats.**

- The absolute figures in this section differ from sections 3 and 3b (for example, "incomplete"
  predictions rose from 32 to 48 on the tuned set, and held-out overall precision and recall are
  lower than in section 3b). The model was re-run for these measurements, and results vary
  between runs even with the same code. The cause of the difference has not been investigated.
  Sections 3 and 3b remain the reference runs; only the within-section on/off comparison above
  is a like-for-like test.
- The suggestion and new-fact figures from these runs are not used. The suggestion stage hit the
  provider's daily token limit partway through the held-out runs.
- Same limits as the rest of this report: small samples, labels written by the author.

## 3c. Business Analyst ratings

One Business Analyst rated a sample of the tool's output using the two rating sheets in
`output/eval` (`review_sheet.csv`, `findings_sheet.csv`). Rater: **<Business Analyst, 7>**.
The sample was drawn from the 22 tuned documents: 35 reported issues (equal quota per kind;
only 3 duplicates exist) and 40 suggestions. The rater saw the requirement text and its source
sentence for every row. Ratings: `data/eval/ratings`. Summary: `python tools/ba_summary.py`.

**Reported issues: is the issue real, and is it useful? (1 to 5)**

| Kind | Rows | Real issue | 95% range | Avg usefulness |
| --- | --- | --- | --- | --- |
| ambiguous | 8 | 88% (7/8) | 53% to 98% | 3.38 |
| incomplete | 8 | 88% (7/8) | 53% to 98% | 3.88 |
| non-testable | 8 | 88% (7/8) | 53% to 98% | 3.00 |
| conflict | 8 | 88% (7/8) | 53% to 98% | 4.62 |
| duplicate | 3 | 100% (3/3) | 44% to 100% | 3.67 |
| all rows | 35 | 89% (31/35) | 74% to 95% | 3.71 |

**Suggestions: is it accurate, and is it useful? (1 to 5)**

| Kind | Rows | Accurate | 95% range | Avg usefulness |
| --- | --- | --- | --- | --- |
| clarification question | 9 | 100% (9/9) | 70% to 100% | 3.56 |
| user story | 10 | 90% (9/10) | 60% to 98% | 3.60 |
| improved requirement | 11 | 91% (10/11) | 62% to 98% | 1.64 |
| acceptance criteria | 10 | 70% (7/10) | 40% to 89% | 2.60 |
| all rows | 40 | 88% (35/40) | 74% to 95% | 2.80 |

How to read this:

- **The issues reported are mostly real (89%),** which agrees with the author's earlier rating
  (adjusted precision 88.5%) and supports the view that the raw precision of 64.8% understates
  quality, because many unplanted findings are genuine.
- **Suggestions are accurate but often not useful.** Improved requirements were rated 1.64 out of
  5: the tool often rewords a requirement without adding information. Acceptance criteria were the
  least accurate (70%) and rated 2.60. Clarification questions and user stories were the most useful
  (about 3.6).
- **Limits:** one rater; 8 to 11 rows per kind, so the ranges are wide; the sample comes from the
  documents used to tune the prompts; the equal quota per kind means "all rows" is not an
  overall rate; there is no second rater, so agreement between raters is unknown.

## Improving suggestions after the BA review

The BA rated improved requirements 1.64 out of 5 and acceptance criteria 2.60 out of 5.
The notes showed that many improved requirements were copies of the source or cosmetic
changes (a comma, a synonym), and that some acceptance criteria invented details. Two
changes were made to the suggestion step only: a code filter that drops a rewrite when it
is at least 85% similar to the source (unless it contains a [TBD] placeholder), and a
stricter prompt. The prompt says to rewrite only when the known issues show a real
problem, to keep the same scope, to use only things the requirement names in acceptance
criteria, to use [TBD] for missing values, and to include a failure case.

Measured on the 22 tuned documents, with the same model and the same documents:

| Measure | Before | After |
| --- | --- | --- |
| Improved requirements produced | 166 | 87 |
| Near copies of the source (similarity of 95% or more) | 65 (39%) | 1 (1%) |
| Suggestions flagged as unsupported by the new-fact check | 16.3% | 13.6% |
| Pipeline warnings | 5 | 0 |

The same measurement on the 5 held-out documents, which were not used to write the filter or
the prompt:

| Measure (held-out) | Before | After |
| --- | --- | --- |
| Improved requirements produced | 53 | 31 |
| Near copies of the source (similarity of 95% or more) | 22 (42%) | 0 (0%) |

One held-out suggestion (in held_01) was left unchecked by the new-fact step after a failed model call, so the tool marked it unsupported to be safe. This does not affect the near-copy result (0 of 31), only the unsupported-rate figure by one item.

Issue detection did not change as a result of this work, because findings are produced
before suggestions. The difference between the earlier baseline and this run for issue
precision comes from the vague-word detector (section 5), not from the suggestion fix.

**Limits of this result.**
- The near-copy rate only measures one failure. It does not show that the remaining
  rewrites are good. The BA has not yet re-rated them.
- Nothing has been measured for acceptance criteria. The prompt change is untested
  beyond the unsupported-fact check, and the BA's score of 2.60 stands until a fresh
  sample is rated.
- The filter and prompt were written after looking at the 22 tuned documents, so that result
  is not independent. The held-out result is a fair check, but it covers only 5 documents
  and 31 rewrites, so it shows the fix is not specific to the tuned set, not how large the
  effect is.
- The tool no longer rewrites requirements that have no finding. Some of those 69
  earlier rewrites may have been useful; this has not been checked.

## 4. Changes made during evaluation and their effect

| Change | Reason | Effect |
| --- | --- | --- |
| New-fact check ignores story and Given/When/Then wording | Normal phrasing such as "As a patient" was flagged as invented | Unsupported flags fell from 67% (first 3 documents) to about 16% |
| Stemmed pair shortlist, 4 neighbours, clearer conflict definition | "Cash only" versus "card or wallet" never reached the model | Conflict recall 100% (was missing this case) |
| Quality prompt separates vague wording from missing detail, allows several findings per requirement | Wrong kind assigned; vague quality statements flagged once | Issue recall 88.8% across 22 documents |
| Classification prompt with sharper definitions | Business rules called functional, constraints mostly wrong | Type accuracy 81.8% to 90.6% |
| Classification reads the original quote | Rewritten text had lost the "Assumption:" prefix | Type accuracy 93.4%; assumptions 4/9 to 9/9 |
| Schema accepts acceptance criteria returned as objects | One batch of suggestions failed in one document | Pipeline warnings 8 down |

| Rule-based vague-word detector merged into the quality stage | Catch vague wording deterministically | No measurable change (section 3c); kept, no gain claimed |

## 5. Good examples

- Conflict found: "A member may borrow up to 5 books at a time" versus "up to 8 books at a time".
- Conflict found after the shortlist fix: payment "in cash only" versus payment "by card or wallet".
- Missing information handled without invention: "Passengers can check in online from 24 hours
  before departure until [TBD: end time]" and "Parents receive a message via [TBD: delivery
  method]".
- Useful clarification questions: "How long is the one-time code valid after generation?", "Who are
  considered the relevant people?".

## 6. Weak examples and limitations

- **Missed "incomplete" requirements on short statements** (72.7% recall): "Delivery partners are
  assigned based on proximity" (how?), "Extra baggage is charged at the standard rate" (which
  rate?), "Confirmation emails must be sent" (when, to whom?). The tool is better at spotting
  vague words than at spotting what is absent.
- **User-story benefits can be invented.** Phrases such as "so that I can securely access my
  account" are the model's inference. The new-fact check is deliberately lenient for the story
  format, so these are not flagged. The analyst review step is the safeguard.
- **Two of five planted duplicates were borderline** (the second statement adds detail). The tool's
  judgement is consistent with its own definition. The gold labels were not changed after the
  results were seen.
- **Minor false positive in the new-fact check:** "during transmission" flagged against the source
  "in transit".
- **Type boundary cases:** constraint versus business rule is subjective; a second labeller would
  likely disagree on some of the 5 cases.
- **Dataset realism.** The tuned documents are short and tidy, and the prompts were tuned on
  them, so those figures are optimistic. The held-out set (section 3b) is messier but small, and
  was written by the AI assistant, not by an independent person. Real emails, meeting notes and
  long specifications remain untested.
- **Other:** scanned PDFs are unsupported; work is not saved automatically (a session can be saved to a file); conflicts
  between requirements with almost no shared wording can still be missed.
- **Run-to-run variation.** Re-running the model on the same documents changed issue counts
  noticeably (for example "incomplete" predictions 32 versus 48 on the tuned set), so differences
  of a few points between runs should not be read as real improvements.

## 7. Conclusions

The pipeline splits requirements reliably, keeps every item linked to its source text, finds
most planted problems (88.8% recall) and avoids most invented facts. Its main weaknesses are
detecting what is missing from a short requirement and over-reporting issues (which the analyst
must review). Results on five unseen documents were consistent with those on the tuned set. It is suitable as an assistant that proposes findings for human review, which is
how the application is designed to be used.
A Business Analyst rated 89% of the sampled issues as real, but rated the improved requirements
and acceptance criteria as only marginally useful (1.6 and 2.6 out of 5), so the issue detection is
the stronger half of the tool.

## 7b. Modules added after the evaluation

Audit trail, session save/load, tracker (Jira) CSV export, stable requirement IDs, version compare
and Docker packaging were added after the measurements in sections 3 and 3b. None of them changes a
model prompt or the model's output, so those results still apply to the analysis itself. The
rule-based vague-wording check does change the findings and was measured separately (see above).

These modules are checked by automated tests (no model calls) and by manual use of the screens, not
by the evaluation set. Specifically:

- The audit trail, tracker export and version compare have unit tests of their rules (for example:
  rejected items are left out of the tracker CSV; a reworded requirement is reported as reworded,
  not as one removed plus one new).
- Version compare matches requirements by wording similarity (80% threshold, chosen by judgement,
  not tuned on data). It has not been measured on real revised documents, and because the model
  splits the text, two runs of the same document can differ slightly.
- The Docker image was built and run once on one Windows machine.

## 8. To complete before submission

1. **Adjusted precision.** Done by the author: 29 of 43 unmatched findings valid, adjusted
   precision 88.5%. Optional: a second person rates the same rows to check agreement.
2. **BA usefulness.** Done by one Business Analyst on 35 issues and 40 suggestions (section 3c).
   Reported issues: 89% real, average usefulness 3.71 out of 5. Suggestions: 88% accurate, average
   usefulness 2.80 out of 5. Rater: <role, years>. A second rater would show how much raters agree.
3. **Held-out test.** Done for 5 documents (section 3b). Optional: add documents written by an
   independent person, ideally from real (sanitised) material.
4. **Second labeller** for the gold labels, ideally a Business Analyst: **[TO FILL]**.
5. **Cold-cache timing** on the higher-limit key: **[TO FILL]**.
6. **Version compare on real revisions.** Try it on two real versions of a requirements document and
   note how many "reworded" matches are correct: **[TO FILL]**.

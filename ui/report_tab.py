import streamlit as st
import pandas as pd

from compare import compare_results, to_csv as compare_to_csv
from session_io import SessionError, from_json
from audit import to_csv as audit_to_csv
from export.report import build_sections, to_csv, to_docx, to_markdown
from export.jira import to_jira_csv
RESULT_KEY = "result"  # change this to the key your review_tab.py uses


def render_report_tab():
    result = st.session_state.get(RESULT_KEY)
    if result is None:
        st.info("Run an analysis on the Input tab first.")
        return

    st.subheader("Report")
    st.caption(
        "Items you rejected are left out of the main report and listed in an appendix. "
        "Items not yet reviewed are labelled as such."
    )

    sections = {s.title: s for s in build_sections(result)}
    status = sections["Review Status"]
    st.markdown("**Review progress**")
    st.dataframe(
        [dict(zip(status.headers, row)) for row in status.rows],
        hide_index=True,
        width="stretch",
    )

    summary = sections["Requirement Summary"].text
    with st.expander("Summary", expanded=True):
        st.write(summary)

    base = (result.document.filename or "requirements").rsplit(".", 1)[0]
    col1, col2, col3 = st.columns(3)
    col1.download_button(
        "Download Word (.docx)",
        data=to_docx(result),
        file_name=f"{base}_report.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        width="stretch",
    )
    col2.download_button(
        "Download Excel/CSV",
        data=to_csv(result).encode("utf-8-sig"),
        file_name=f"{base}_report.csv",
        mime="text/csv",
        width="stretch",
    )
    col3.download_button(
        "Download Markdown",
        data=to_markdown(result).encode("utf-8"),
        file_name=f"{base}_report.md",
        mime="text/markdown",
        width="stretch",
    )
    st.markdown("**Compare with an earlier version**")
    st.caption("Upload a session file you saved earlier. The app compares it with the analysis open now "
               "and shows what is unchanged, reworded, new or removed.")
    earlier = st.file_uploader("Earlier session (.json)", type=["json"], key="compare_upload")
    if earlier is not None:
        try:
            previous, _ = from_json(earlier.getvalue().decode("utf-8-sig"))
        except (SessionError, UnicodeDecodeError) as exc:
            st.error(str(exc) if isinstance(exc, SessionError) else "This file is not a text file.")
        else:
            comparison = compare_results(previous, result)
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Unchanged", comparison.count("unchanged"))
            c2.metric("Reworded", comparison.count("reworded"))
            c3.metric("New", comparison.count("new"))
            c4.metric("Removed", comparison.count("removed"))
            show = st.multiselect("Show", ["new", "reworded", "removed", "unchanged"],
                                  default=["new", "reworded", "removed"], key="compare_show")
            st.dataframe(
                pd.DataFrame([
                    {"change": r.status, "earlier": r.old_text, "now": r.new_text,
                     "issues added": ", ".join(r.issues_added),
                     "issues resolved": ", ".join(r.issues_resolved)}
                    for r in comparison.rows if r.status in show
                ]),
                hide_index=True,
                width="stretch",
            )
            st.download_button(
                "Download comparison (.csv)",
                data=compare_to_csv(comparison).encode("utf-8-sig"),
                file_name=f"{base}_comparison.csv",
                mime="text/csv",
            )

    st.markdown("**Send to a tracker**")
    st.caption("Rows for Jira or similar tools. Only reviewed (accepted or edited) suggestions are included; "
               "rejected requirements are left out.")
    st.download_button(
        "Download tracker CSV (Jira)",
        data=to_jira_csv(result).encode("utf-8-sig"),
        file_name=f"{base}_jira.csv",
        mime="text/csv",
    )
    
    st.markdown("**Audit log**")
    events = result.audit_log
    st.caption(f"{len(events)} review action(s) recorded." if events
               else "No review actions recorded yet. Accept, edit or reject items on the Review tab.")
    if events:
        with st.expander("Show history (newest first)"):
            st.dataframe(
                [{"time (UTC)": e.timestamp, "reviewer": e.actor, "item": e.item_id,
                  "change": f"{e.old_status.value} → {e.new_status.value}", "what": e.item_label}
                 for e in reversed(events)],
                hide_index=True,
                width="stretch",
            )
    st.download_button(
        "Download audit log (.csv)",
        data=audit_to_csv(result).encode("utf-8-sig"),
        file_name=f"{base}_audit_log.csv",
        mime="text/csv",
        disabled=not events,
    )

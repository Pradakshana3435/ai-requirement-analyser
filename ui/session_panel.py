import streamlit as st

import config
from session_io import SessionError, from_json, session_filename, to_json

RESULT_KEY = "result"  # the same key the other tabs use


def render_session_panel():
    st.text_input("Reviewer name (optional)", key="reviewer",
                  help="Recorded in the audit log with every accept, edit and reject.")
    st.markdown("**Session**")

    notice = st.session_state.pop("session_notice", None)
    if notice:
        st.success(notice["message"])
        for warning in notice["warnings"]:
            st.warning(warning)

    result = st.session_state.get(RESULT_KEY)
    if result is not None:
        st.download_button(
            "Save session (.json)",
            data=to_json(result),
            file_name=session_filename(result),
            mime="application/json",
            width="stretch",
        )
    st.caption(
        "Refreshing the browser clears your work, so save a session to continue later. "
        "The file contains your document text; keep it private."
    )

    uploaded = st.file_uploader("Load a saved session", type=["json"], key="session_upload")
    if uploaded is None:
        return

    token = f"{uploaded.name}:{uploaded.size}:{getattr(uploaded, 'file_id', '')}"
    if st.session_state.get("session_loaded_token") == token:
        return  # already loaded; do not overwrite review work on every rerun
    if uploaded.size > config.MAX_UPLOAD_MB * 1024 * 1024:
        st.error(f"That file is larger than {config.MAX_UPLOAD_MB} MB.")
        return
    try:
        loaded, warnings = from_json(uploaded.getvalue().decode("utf-8-sig"))
    except (SessionError, UnicodeDecodeError) as exc:
        st.error(str(exc) if isinstance(exc, SessionError) else "This file is not a text file.")
        return

    st.session_state[RESULT_KEY] = loaded
    st.session_state["session_loaded_token"] = token
    for key in ("rv_page", "rv_sig"):  # review paging belongs to the previous result
        st.session_state.pop(key, None)
    st.session_state["view"] = "3. Review"
    st.session_state["session_notice"] = {
        "message": f"Loaded {len(loaded.requirements)} requirements from {uploaded.name}.",
        "warnings": warnings,
    }
    st.rerun()
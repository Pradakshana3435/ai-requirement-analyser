from streamlit.testing.v1 import AppTest

from tests.test_report import make_result


def panel_app():
    import streamlit as st
    from ui.session_panel import render_session_panel
    with st.sidebar:
        render_session_panel()
    st.radio("View", ["1. Input", "2. Inventory", "3. Review", "4. Report"], key="view")


def test_panel_without_result_has_no_save_button():
    at = AppTest.from_function(panel_app, default_timeout=30).run()
    assert not at.exception
    assert not at.sidebar.get("download_button")


def test_panel_with_result_offers_a_save_button():
    at = AppTest.from_function(panel_app, default_timeout=30)
    at.session_state["result"] = make_result()
    at.run()
    assert not at.exception
    assert len(at.sidebar.get("download_button")) == 1
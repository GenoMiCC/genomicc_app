"""Manage the lifetime of uploads in Streamlit 1.49 sessions."""

from sys import maxsize

import streamlit as st
from streamlit import config
from streamlit.runtime import exists, get_instance
from streamlit.runtime.scriptrunner import get_script_run_ctx


def configure_upload_privacy() -> None:
    # Keep tables, charts, and browser downloads out of the shared HTTP message cache.
    config.set_option("global.minCachedMessageSize", float(maxsize))
    if exists() and not config.get_option("global.appTest"):
        # Streamlit's reconnect cache may retain expired sessions until another write.
        # Use its normal shutdown path on disconnect to release uploads immediately.
        manager = get_instance()._session_mgr
        manager.disconnect_session = manager.close_session


def clear_upload_session() -> None:
    generation = st.session_state.get("upload_generation", 0)
    context = get_script_run_ctx()
    if context is not None:
        context.uploaded_file_mgr.remove_session_files(context.session_id)
    # Invalidate file widgets as well as the parsed tables and analysis results.
    st.session_state.clear()
    st.session_state["upload_generation"] = generation + 1

import streamlit as st


def future_modules(names: list[str]) -> None:
    st.subheader("Future modules")
    cols = st.columns(3)
    for i, name in enumerate(names):
        cols[i % 3].info(f"🔒 {name}\n\nPlanned module")

import streamlit as st


def metric_row(items: list[tuple[str, str | int]]) -> None:
    for col, (label, value) in zip(st.columns(len(items)), items):
        col.metric(label, value)

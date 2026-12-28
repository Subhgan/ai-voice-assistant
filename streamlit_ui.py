
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="AI Voice Assistant",
    page_icon="🎙️",
    layout="centered"
)

html_file = Path(__file__).parent / "static" / "index.html"
html = html_file.read_text(encoding="utf-8")

components.html(
    html,
    height=750,
    scrolling=False
)

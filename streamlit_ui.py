
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="AI Voice Assistant",
    page_icon="🎙️",
    layout="centered"
)

base_dir = Path(__file__).resolve().parent
html_file = base_dir / "static" / "index.html"

if not html_file.exists():
    st.error("index.html not found")
    st.write("App folder:", str(base_dir))
    st.write("Files:", [p.name for p in base_dir.iterdir()])

    static_dir = base_dir / "static"
    st.write("Static folder exists:", static_dir.exists())

    if static_dir.exists():
        st.write("Static files:", [p.name for p in static_dir.iterdir()])

    st.stop()

html = html_file.read_text(encoding="utf-8")

components.html(
    html,
    height=750,
    scrolling=False
)

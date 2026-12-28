from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="AI Voice Assistant",
    page_icon="🎙️",
    layout="centered"
)

BASE_DIR = Path(__file__).resolve().parent
HTML_FILE = BASE_DIR / "static" / "index.html"

try:
    html = HTML_FILE.read_text(encoding="utf-8")

except FileNotFoundError:
    st.error("static/index.html file nahi mili.")

    st.write("App directory:", str(BASE_DIR))

    if BASE_DIR.exists():
        st.write(
            "Available files:",
            [p.name for p in BASE_DIR.iterdir()]
        )

    static_dir = BASE_DIR / "static"

    if static_dir.is_dir():
        st.write(
            "Static folder files:",
            [p.name for p in static_dir.iterdir()]
        )
    else:
        st.error("Static folder bhi missing hai.")

    st.stop()

components.html(
    html,
    height=750,
    scrolling=False
)


import os
from pathlib import Path

import streamlit as st
from starlette.routing import Mount

# Load Gemini API key before importing backend
try:
    os.environ["GEMINI_API_KEY"] = str(
        st.secrets["GEMINI_API_KEY"]
    )
except Exception:
    pass

from voice_backend import voice_app

app = st.App(
    Path(__file__).with_name("streamlit_ui.py"),
    routes=[
        Mount("/voice", app=voice_app)
    ]
)


import os
from pathlib import Path

import streamlit as st
from starlette.routing import Mount

# Gemini API key Streamlit Secrets se load karein
try:
    os.environ["GEMINI_API_KEY"] = str(
        st.secrets["GEMINI_API_KEY"]
    )
except Exception:
    pass

# Backend ko key set hone ke baad import karein
from voice_backend import voice_app

# Streamlit UI ke saath voice WebSocket mount karein
app = st.App(
    Path(__file__).with_name("streamlit_ui.py"),
    routes=[
        Mount("/voice", app=voice_app)
    ]
)

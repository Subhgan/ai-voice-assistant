
import os
import streamlit as st
from starlette.routing import Mount

# Read Gemini key from Streamlit Secrets
try:
    key = st.secrets.get("GEMINI_API_KEY")
    if key:
        os.environ["GEMINI_API_KEY"] = str(key)
except Exception:
    pass

from voice_backend import voice_app

# Streamlit interface + FastAPI WebSocket on the same app
app = st.App(
    "streamlit_ui.py",
    routes=[
        Mount("/voice", app=voice_app)
    ]
)

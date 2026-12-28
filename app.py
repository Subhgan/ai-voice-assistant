import os
from pathlib import Path

import streamlit as st
from starlette.routing import Mount, Route
from starlette.responses import HTMLResponse

try:
    os.environ["GEMINI_API_KEY"] = st.secrets["GEMINI_API_KEY"]
except Exception:
    pass

from voice_backend import voice_app

BASE_DIR = Path(__file__).resolve().parent

async def assistant_page(request):
    html_path = BASE_DIR / "static" / "index.html"

    if not html_path.is_file():
        return HTMLResponse(
            f"HTML missing. App folder: {BASE_DIR}",
            status_code=500
        )

    return HTMLResponse(
        html_path.read_text(encoding="utf-8")
    )

app = st.App(
    lambda: st.write("Voice Assistant"),
    routes=[
        Route("/assistant", assistant_page),
        Mount("/voice", app=voice_app),
    ],
)

import os
import asyncio
import base64
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, WebSocket
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("Gemini API key not found")

client = genai.Client(
    api_key=api_key,
    http_options={"api_version": "v1beta"}
)

MODEL = "gemini-4-live"

SYSTEM_INSTRUCTION = """
You are a helpful, intelligent, general-purpose AI assistant.

You can answer questions about:
- General knowledge, science, history and technology.
- Mathematics and problem solving.
- Programming, coding and debugging.
- Education and learning.
- Writing, translation and explanations.
- Everyday life and general conversations.

Instructions:
- Answer accurately and clearly.
- Explain difficult topics step by step.
- Understand English, Urdu and Roman Urdu.
- Reply in the same language the user uses.
- Be friendly, natural and respectful.
- If you do not know something, say so honestly.
- Do not invent facts.
- Keep simple answers short and detailed answers organized.
- For news, prices or recent events, always use Google Search and mention the date of the news.
"""

app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def home():
    return FileResponse("static/index.html")


@app.websocket("/voice")
async def voice(websocket: WebSocket):

    await websocket.accept()

    async def send_audio(session):
        while True:
            data = await websocket.receive_bytes()

            await session.send_realtime_input(
                audio=types.Blob(
                    data=data,
                    mime_type="audio/pcm;rate=16000"
                )
            )

    async def receive_audio(session):
        while True:
            async for response in session.receive():

                content = response.server_content

                if content and content.interrupted:
                    await websocket.send_json({
                        "type": "interrupted"
                    })

                if response.data:
                    audio = base64.b64encode(response.data).decode("utf-8")

                    await websocket.send_json({
                        "type": "audio",
                        "data": audio
                    })

    today = datetime.now(timezone(timedelta(hours=5))).strftime("%d %B %Y")

    config = {
        "response_modalities": ["AUDIO"],
        "tools": [{"google_search": {}}],
        "system_instruction": SYSTEM_INSTRUCTION
        + f"\nToday's date in Pakistan is {today}."
    }

    try:
        async with client.aio.live.connect(
            model=MODEL,
            config=config
        ) as session:

            await websocket.send_json({
                "type": "connected"
            })

            async with asyncio.TaskGroup() as tg:
                tg.create_task(send_audio(session))
                tg.create_task(receive_audio(session))

    except Exception as e:
        print("Voice connection ended:", e)
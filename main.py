import os
import asyncio
import base64
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, Request, WebSocket
from fastapi.responses import HTMLResponse, PlainTextResponse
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
DB_PATH = os.getenv("DB_PATH", "history.db")

SYSTEM_INSTRUCTION = """
You are a helpful, friendly, general-purpose AI assistant.
- Understand English, Urdu and Roman Urdu, and reply in the user's language.
- Answer accurately and clearly. Explain difficult topics step by step.
- Keep simple answers short.
- Do not invent facts. If you do not know something, say so.
- You do not have live news. Say so if asked about very recent events.
"""

HISTORY_LINKS = """
<p style="text-align:center;position:relative;z-index:10">
  <a href="/history" target="_blank" style="color:#4da3ff">History dekhen</a>
  &nbsp;|&nbsp;
  <a href="/clear-history" target="_blank" style="color:#4da3ff">History delete karen</a>
</p>
"""


def run_sql(sql, params=()):
    db = sqlite3.connect(DB_PATH)
    with db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS history "
            "(id INTEGER PRIMARY KEY, uid TEXT, role TEXT, text TEXT)"
        )
        rows = db.execute(sql, params).fetchall()
    db.close()
    return rows


def save(uid, role, text):
    if uid and text.strip():
        run_sql(
            "INSERT INTO history (uid, role, text) VALUES (?, ?, ?)",
            (uid, role, text.strip())
        )


def past_chat(uid):
    rows = run_sql(
        "SELECT role, text FROM history WHERE uid = ? ORDER BY id DESC LIMIT 20",
        (uid,)
    )
    return "\n".join(f"{role}: {text}" for role, text in reversed(rows))[-6000:]


app = FastAPI()

app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def home(request: Request):
    with open("static/index.html", encoding="utf-8") as file:
        page = file.read()

    if 'href="/history"' not in page:
        page = page.replace("</body>", HISTORY_LINKS + "</body>")

    response = HTMLResponse(page)
    if "uid" not in request.cookies:
        response.set_cookie(
            "uid", uuid.uuid4().hex,
            max_age=31536000, httponly=True, samesite="lax"
        )
    return response


@app.get("/history")
async def show_history(request: Request):
    chat = past_chat(request.cookies.get("uid"))
    return PlainTextResponse(chat or "Abhi koi history nahi hai.")


@app.get("/clear-history")
async def clear_history(request: Request):
    run_sql("DELETE FROM history WHERE uid = ?", (request.cookies.get("uid"),))
    return PlainTextResponse("History delete ho gayi.")


@app.websocket("/voice")
async def voice(websocket: WebSocket):

    await websocket.accept()
    uid = websocket.cookies.get("uid")
    heard = {"User": "", "Assistant": ""}

    def save_turn():
        for role in heard:
            save(uid, role, heard[role])
            heard[role] = ""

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

                if content:
                    if content.input_transcription:
                        heard["User"] += content.input_transcription.text or ""

                    if content.output_transcription:
                        heard["Assistant"] += content.output_transcription.text or ""

                    if content.interrupted:
                        await websocket.send_json({"type": "interrupted"})

                    if content.turn_complete:
                        save_turn()

                if response.data:
                    audio = base64.b64encode(response.data).decode("utf-8")

                    await websocket.send_json({
                        "type": "audio",
                        "data": audio
                    })

    today = datetime.now(timezone(timedelta(hours=5))).strftime("%d %B %Y")
    instruction = SYSTEM_INSTRUCTION + f"\nToday's date in Pakistan is {today}."

    history = past_chat(uid)
    if history:
        instruction += (
            "\n\nEarlier conversation with this user, for memory only:\n" + history
        )

    config = {
        "response_modalities": ["AUDIO"],
        "system_instruction": instruction,
        "input_audio_transcription": {},
        "output_audio_transcription": {}
    }

    try:
        async with client.aio.live.connect(
            model=MODEL,
            config=config
        ) as session:

            await websocket.send_json({"type": "connected"})

            async with asyncio.TaskGroup() as tg:
                tg.create_task(send_audio(session))
                tg.create_task(receive_audio(session))

    except Exception as e:
        print("Voice connection ended:", e)

    finally:
        save_turn()
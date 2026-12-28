
import os
import asyncio
import base64

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from google import genai
from google.genai import types

api_key = os.getenv("GEMINI_API_KEY")

voice_app = FastAPI()

@voice_app.websocket("/")
async def voice(websocket: WebSocket):
    await websocket.accept()

    if not api_key:
        await websocket.close(code=1011)
        return

    client = genai.Client(
        api_key=api_key,
        http_options={"api_version": "v1beta"}
    )

    MODEL = "gemini-4-live"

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
                    audio = base64.b64encode(
                        response.data
                    ).decode("utf-8")

                    await websocket.send_json({
                        "type": "audio",
                        "data": audio
                    })

    try:
        async with client.aio.live.connect(
            model=MODEL,
            config={
                "response_modalities": ["AUDIO"],
                "system_instruction": """
                You are a helpful general-purpose AI assistant.
                Understand English, Urdu and Roman Urdu.
                Reply in the same language as the user.
                Be friendly, accurate and natural.
                """
            }
        ) as session:

            await websocket.send_json({
                "type": "connected"
            })

            async with asyncio.TaskGroup() as tg:
                tg.create_task(send_audio(session))
                tg.create_task(receive_audio(session))

    except WebSocketDisconnect:
        print("User disconnected")

    except Exception as e:
        print("Voice connection error:", e)
        try:
            await websocket.close(code=1011)
        except Exception:
            pass

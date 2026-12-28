
import os
import asyncio
import base64

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from google import genai
from google.genai import types

voice_app = FastAPI()


@voice_app.websocket("/")
async def voice(websocket: WebSocket):
    await websocket.accept()

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        await websocket.send_json({
            "type": "error",
            "message": "Gemini API key is missing"
        })
        await websocket.close(code=1011)
        return

    client = genai.Client(
        api_key=api_key,
        http_options={"api_version": "v1beta"}
    )

    model = "gemini-4-live"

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
            model=model,
            config={
                "response_modalities": ["AUDIO"],
                "system_instruction": """
                You are a helpful, friendly AI voice assistant.
                Understand English, Urdu and Roman Urdu.
                Reply in the same language the user speaks.
                Give natural, accurate and clear answers.
                Keep simple answers short.
                """
            }
        ) as session:

            await websocket.send_json({
                "type": "connected"
            })

            tasks = [
                asyncio.create_task(send_audio(session)),
                asyncio.create_task(receive_audio(session))
            ]

            try:
                done, pending = await asyncio.wait(
                    tasks,
                    return_when=asyncio.FIRST_COMPLETED
                )

                for task in pending:
                    task.cancel()

                await asyncio.gather(
                    *pending,
                    return_exceptions=True
                )

                for task in done:
                    task.result()

            finally:
                for task in tasks:
                    if not task.done():
                        task.cancel()

                await asyncio.gather(
                    *tasks,
                    return_exceptions=True
                )

    except WebSocketDisconnect:
        print("User disconnected")

    except Exception as e:
        print("Gemini voice error:", repr(e))
        try:
            await websocket.close(code=1011)
        except Exception:
            pass

import os
import asyncio
import pyaudio
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise ValueError("Gemini API key not found in .env")

client = genai.Client(
    api_key=api_key,
    http_options={"api_version": "v1beta"}
)

MODEL = "gemini-4-live"

MICROPHONE = 1
SPEAKER = 3

INPUT_RATE = 16000
OUTPUT_RATE = 24000
CHUNK = 1024

audio = pyaudio.PyAudio()


async def send_audio(session, mic):
    while True:
        data = await asyncio.to_thread(
            mic.read,
            CHUNK,
            exception_on_overflow=False
        )

        await session.send_realtime_input(
            audio=types.Blob(
                data=data,
                mime_type="audio/pcm;rate=16000"
            )
        )


async def receive_audio(session, queue):
    while True:
        async for response in session.receive():
            content = response.server_content

            if content and content.interrupted:
                while not queue.empty():
                    queue.get_nowait()

            if response.data:
                await queue.put(response.data)


async def play_audio(queue, speaker):
    while True:
        data = await queue.get()
        await asyncio.to_thread(speaker.write, data)


async def main():
    mic = None
    speaker = None
    queue = asyncio.Queue()

    try:
        print("Connecting to Gemini Live...")

        async with client.aio.live.connect(
            model=MODEL,
            config={"response_modalities": ["AUDIO"]}
        ) as session:

            print("Gemini Live connected successfully!")

            mic = audio.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=INPUT_RATE,
                input=True,
                input_device_index=MICROPHONE,
                frames_per_buffer=CHUNK
            )

            speaker = audio.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=OUTPUT_RATE,
                output=True,
                output_device_index=SPEAKER
            )

            print("Assistant is listening... Speak now!")

            async with asyncio.TaskGroup() as tg:
                tg.create_task(send_audio(session, mic))
                tg.create_task(receive_audio(session, queue))
                tg.create_task(play_audio(queue, speaker))

    except Exception as e:
        print("Connection or audio error:", e)

    finally:
        if mic:
            mic.close()

        if speaker:
            speaker.close()

        audio.terminate()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nAssistant stopped.")
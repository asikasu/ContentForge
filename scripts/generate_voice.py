import asyncio
import edge_tts

TEXT_FILE = "output/script.txt"
VOICE_FILE = "output/voice.mp3"

async def generate():
    with open(TEXT_FILE, "r", encoding="utf-8") as f:
        text = f.read()

    communicate = edge_tts.Communicate(
        text,
        voice="en-US-AriaNeural"
    )

    await communicate.save(VOICE_FILE)

asyncio.run(generate())

print("Voice created!")
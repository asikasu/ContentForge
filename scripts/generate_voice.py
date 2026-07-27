import asyncio
import edge_tts
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

TEXT_FILE = os.path.join(BASE_DIR, "output", "script.txt")
VOICE_FILE = os.path.join(BASE_DIR, "output", "voice.mp3")

async def generate():
    if not os.path.exists(TEXT_FILE):
        print(f"Алдаа: script.txt олдсонгүй: {TEXT_FILE}")
        return

    with open(TEXT_FILE, "r", encoding="utf-8") as f:
        text = f.read()

    communicate = edge_tts.Communicate(text, voice="en-US-AriaNeural")
    await communicate.save(VOICE_FILE)
    print(f"Voice saved to: {VOICE_FILE}")

if __name__ == "__main__":
    asyncio.run(generate())

import asyncio
import edge_tts
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


async def generate(text=None, voice="en-US-AriaNeural", output=None):
    if text is None:
        text_file = os.path.join(BASE_DIR, "output", "script.txt")
        if not os.path.exists(text_file):
            print(f"Алдаа: script олдсонгүй: {text_file}")
            return
        with open(text_file, "r", encoding="utf-8") as f:
            text = f.read()

    if output is None:
        output = os.path.join(BASE_DIR, "output", "voice.mp3")

    os.makedirs(os.path.dirname(output) or ".", exist_ok=True)
    communicate = edge_tts.Communicate(text, voice=voice)
    await communicate.save(output)
    print(f"Voice saved to: {output}")
    return output


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--text", type=str, help="Text to speak")
    parser.add_argument("--voice", type=str, default="en-US-AriaNeural", help="Voice name")
    parser.add_argument("--output", type=str, help="Output file path")
    args = parser.parse_args()

    asyncio.run(generate(text=args.text, voice=args.voice, output=args.output))

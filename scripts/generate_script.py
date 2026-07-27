import google.generativeai as genai
from dotenv import load_dotenv
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
model = genai.GenerativeModel("gemini-2.5-flash")

response = model.generate_content(
    """
    Create a viral YouTube Shorts script.

    Topic: AI Facts
    Length: 45 seconds
    Language: English

    Hook first 3 seconds.
    """
)

script = response.text
print(script)

output_path = os.path.join(BASE_DIR, "output", "script.txt")
os.makedirs(os.path.dirname(output_path), exist_ok=True)

with open(output_path, "w", encoding="utf-8") as f:
    f.write(script)

print(f"Script saved to: {output_path}")

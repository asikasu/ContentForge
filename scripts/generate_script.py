import google.generativeai as genai
from dotenv import load_dotenv
import os

load_dotenv()

print("API KEY =", os.getenv("GEMINI_API_KEY"))

genai.configure(
    api_key=os.getenv("GEMINI_API_KEY")
)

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

os.makedirs("output", exist_ok=True)

with open(
    "output/script.txt",
    "w",
    encoding="utf-8"
) as f:
    f.write(script)
import os
import json
import webbrowser
from urllib.parse import urlencode, parse_qs
import requests
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))

TOKEN_FILE = os.path.join(BASE_DIR, ".yt_token.json")
CODE_FILE = os.path.join(BASE_DIR, "output", "auth_code.txt")
CLIENT_ID = os.getenv("YT_CLIENT_ID")
CLIENT_SECRET = os.getenv("YT_CLIENT_SECRET")

params = {
    "client_id": CLIENT_ID,
    "redirect_uri": "http://localhost",
    "response_type": "code",
    "scope": "https://www.googleapis.com/auth/youtube.upload",
    "access_type": "offline",
    "prompt": "consent"
}

auth_url = f"https://accounts.google.com/o/oauth2/auth?{urlencode(params)}"
webbrowser.open(auth_url)

print("Browser нээгдлээ!")
print("1. Google-д нэвтрэх → YouTube channel сонгох → Allow")
print("2. Browser-д redirect болно")
print("3. URL хуудсыг хар: https://localhost/?code=XXXXX")
print("4. code= хэсгийг copy хийж output/auth_code.txt файлд хийнэ үү")
print(f"\nURL: {auth_url}")

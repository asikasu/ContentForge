"""
YouTube OAuth Re-auth - шинэ refresh token авах
Ашиглах: python scripts/yt_reauth.py

1. Browser нээгдэнэ -> Google-д нэвтрэх -> Allow
2. Redirect URL-аас code=... хэсгийг copy хийж
   output/auth_code.txt файл руу paste хийгээрэй
3. Скрипт автоматаар .yt_token.json хадгалж, refresh token-ийг хэвлэнэ
"""
import os
import sys
import json
import time
import webbrowser
from urllib.parse import urlencode, parse_qs

from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))

TOKEN_FILE = os.path.join(BASE_DIR, ".yt_token.json")
CODE_FILE = os.path.join(BASE_DIR, "output", "auth_code.txt")
CLIENT_ID = os.getenv("YT_CLIENT_ID", "").strip()
CLIENT_SECRET = os.getenv("YT_CLIENT_SECRET", "").strip()
REDIRECT_URI = "http://localhost"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def get_auth_url():
    params = {
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "access_type": "offline",
        "prompt": "consent",
    }
    return "https://accounts.google.com/o/oauth2/auth?" + urlencode(params)


def wait_for_code(timeout_minutes=5):
    original = ""
    if os.path.exists(CODE_FILE):
        with open(CODE_FILE, encoding="utf-8") as f:
            original = f.read().strip()

    print(f"\n{timeout_minutes} минут хүлээж байна (code файлд оруулах):")
    print(f"  {CODE_FILE}")

    deadline = time.time() + timeout_minutes * 60
    while time.time() < deadline:
        content = ""
        if os.path.exists(CODE_FILE):
            with open(CODE_FILE, encoding="utf-8") as f:
                content = f.read().strip()
        if content and content != original and "code=" in content:
            return content
        time.sleep(2)
    return None


def exchange_code(content):
    import requests

    qs_part = content if content.startswith("?") else content.split("?", 1)[-1]
    code = parse_qs(qs_part).get("code", [None])[0]
    if not code:
        print("Алдаа: code олдсонгүй. Бүтэн redirect URL эсвэл code=... хэсгийг paste хийнэ үү.")
        return None

    token_data = {
        "code": code,
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "redirect_uri": REDIRECT_URI,
        "grant_type": "authorization_code",
    }
    resp = requests.post("https://oauth2.googleapis.com/token", data=token_data, timeout=30)
    if resp.status_code != 200:
        print(f"Алдаа: {resp.status_code} - {resp.text[:300]}")
        return None

    token = resp.json()
    if "refresh_token" not in token:
        print("refresh_token байхгүй! (prompt=consent дээр Allow дарсан эсэхээ шалгана уу)")
        return None
    return token


def main():
    if not CLIENT_ID or not CLIENT_SECRET:
        print("YT_CLIENT_ID / YT_CLIENT_SECRET .env файлд байхгүй байна!")
        return 1

    os.makedirs(os.path.dirname(CODE_FILE), exist_ok=True)
    auth_url = get_auth_url()

    print("=" * 60)
    print("YouTube OAuth Re-auth")
    print("=" * 60)
    print("1. Browser нээгдэнэ -> Google-д нэвтрэх -> Allow дарна уу")
    print("2. Redirect болсны дараа browser-ын URL-г copy хийгээрэй")
    print("   (http://localhost/?code=XXXXX... хэлбэртэй байна)")
    print("3. Тэр URL-г output/auth_code.txt файл руу paste хийнэ үү")
    print(f"\nAuth URL (өөрөө нээхэд):\n{auth_url}\n")

    try:
        webbrowser.open(auth_url)
        print("(Browser автоматаар нээгдлээ)")
    except Exception:
        pass

    content = wait_for_code()
    if not content:
        print("\nХугацаа дууссан. Дахин оролдох: python scripts/yt_reauth.py")
        return 1

    token = exchange_code(content)
    if not token:
        return 1

    token.setdefault("token_uri", "https://oauth2.googleapis.com/token")
    token.setdefault("client_id", CLIENT_ID)
    token.setdefault("client_secret", CLIENT_SECRET)
    token.setdefault("scopes", SCOPES)

    with open(TOKEN_FILE, "w", encoding="utf-8") as f:
        json.dump(token, f, indent=2)

    print(f"\nToken хадгалагдлаа: {TOKEN_FILE}")
    print("\nGitHub Actions-д оруулах YT_REFRESH_TOKEN:")
    print(token["refresh_token"])
    return 0


if __name__ == "__main__":
    sys.exit(main())

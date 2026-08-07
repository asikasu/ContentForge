"""
YouTube OAuth - Manual token setup
Terminal-д ажиллахуйц
"""
import os
import sys
import json
import webbrowser
from urllib.parse import urlencode, parse_qs
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))

TOKEN_FILE = os.path.join(BASE_DIR, ".yt_token.json")
CLIENT_ID = os.getenv("YT_CLIENT_ID")
CLIENT_SECRET = os.getenv("YT_CLIENT_SECRET")
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
REDIRECT_URI = "http://localhost:8080"


class OAuthHandler(BaseHTTPRequestHandler):
    auth_code = None

    def do_GET(self):
        query = parse_qs(self.path.split("?")[1] if "?" in self.path else "")
        if "code" in query:
            OAuthHandler.auth_code = query["code"][0]
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(b"<h1>Authorization successful! You can close this window.</h1>")
        else:
            self.send_response(400)
            self.end_headers()
            self.wfile.write(b"Authorization failed")

    def log_message(self, format, *args):
        pass


def main():
    if not CLIENT_ID or not CLIENT_SECRET:
        print("YT_CLIENT_ID / YT_CLIENT_SECRET .env файлд байхгүй!")
        return

    params = {
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "access_type": "offline",
        "prompt": "consent"
    }

    auth_url = f"https://accounts.google.com/o/oauth2/auth?{urlencode(params)}"

    print("\n" + "=" * 60)
    print("YouTube OAuth Setup")
    print("=" * 60)
    print(f"\n1. Энэ URL-ийг browser-д нээнэ үү:\n")
    print(f"   {auth_url}\n")
    print("2. Google-д нэвтрэх → YouTube channel сонгох → Allow")
    print("3. Browser дээр authorization code гарч ирнэ")
    print("4. Энд code-г paste хийнэ үү:\n")

    try:
        webbrowser.open(auth_url)
        print("   (Browser автоматаар нээгдлээ)")
    except:
        pass

    auth_code = input("   Authorization code: ").strip()

    if not auth_code:
        print("Code оруулаагүй!")
        return

    import requests

    token_data = {
        "code": auth_code,
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
        "redirect_uri": REDIRECT_URI,
        "grant_type": "authorization_code"
    }

    resp = requests.post("https://oauth2.googleapis.com/token", data=token_data)

    if resp.status_code == 200:
        token = resp.json()
        with open(TOKEN_FILE, "w") as f:
            json.dump(token, f, indent=2)
        print(f"\nToken хадгалагдлаа: {TOKEN_FILE}")
        print("YouTube upload ашиглахад бэлэн боллоо!")
    else:
        print(f"\nАлдаа: {resp.status_code} - {resp.text}")


if __name__ == "__main__":
    main()

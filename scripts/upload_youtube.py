import os
import sys
import json
import time
import random
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOKEN_FILE = os.path.join(BASE_DIR, ".yt_token.json")

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

NICHE_TAGS = {
    "ai_facts": ["AI", "artificial intelligence", "did you know", "tech facts", "amazing facts", "AI facts"],
    "tech_news": ["tech news", "technology", "innovation", "latest tech", "gadgets", "future tech"],
    "motivational": ["motivation", "inspiration", "success", "mindset", "self improvement", "life lessons"]
}

NICHE_DESCRIPTIONS = {
    "ai_facts": "Daily AI facts that will blow your mind! Subscribe for more amazing technology discoveries.",
    "tech_news": "The latest tech news you need to know! Subscribe for daily technology updates.",
    "motivational": "Daily motivation to fuel your success! Subscribe and transform your mindset."
}


def _write_token_from_env():
    refresh_token = os.getenv("YT_REFRESH_TOKEN")
    client_id = os.getenv("YT_CLIENT_ID")
    client_secret = os.getenv("YT_CLIENT_SECRET")
    if not refresh_token or not client_id or not client_secret:
        return False

    token_data = {
        "token": os.getenv("YT_ACCESS_TOKEN", ""),
        "refresh_token": refresh_token,
        "token_uri": "https://oauth2.googleapis.com/token",
        "client_id": client_id,
        "client_secret": client_secret,
        "scopes": SCOPES,
    }
    with open(TOKEN_FILE, "w", encoding="utf-8") as f:
        json.dump(token_data, f, indent=2)
    return True


def get_authenticated_service():
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
    except ImportError:
        print("google-auth libraries суугаагүй. pip install google-auth google-auth-oauthlib google-auth-httplib2")
        sys.exit(1)

    if not os.path.exists(TOKEN_FILE):
        _write_token_from_env()

    creds = None
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, "r") as f:
            token_data = json.load(f)
        token_data.setdefault("client_id", os.getenv("YT_CLIENT_ID", ""))
        token_data.setdefault("client_secret", os.getenv("YT_CLIENT_SECRET", ""))
        creds = Credentials.from_authorized_user_info(token_data, SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            client_id = os.getenv("YT_CLIENT_ID")
            client_secret = os.getenv("YT_CLIENT_SECRET")
            if not client_id or not client_secret:
                print("YT_CLIENT_ID / YT_CLIENT_SECRET .env файлд байхгүй байна.")
                print("\nSetup заавар:")
                print("1. https://console.cloud.google.com → APIs → YouTube Data API v3 enable")
                print("2. Credentials → OAuth 2.0 Client ID → Desktop app")
                print("3. client_id, client_secret-г .env файлд нэмнэ үү")
                return None

            client_config = {
                "installed": {
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": ["http://localhost"]
                }
            }
            flow = InstalledAppFlow.from_client_config(client_config, SCOPES)
            creds = flow.run_local_server(port=0, open_browser=False)

        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())

    from googleapiclient.discovery import build
    return build("youtube", "v3", credentials=creds)


def upload_video(video_path, title, description, tags=None, niche="ai_facts",
                 category_id="28", privacy_status="public"):
    if not os.path.exists(video_path):
        print(f"Видео файл олдсонгүй: {video_path}")
        return None

    youtube = get_authenticated_service()
    if not youtube:
        return None

    if not tags:
        tags = NICHE_TAGS.get(niche, NICHE_TAGS["ai_facts"])

    niche_desc = NICHE_DESCRIPTIONS.get(niche, "")
    full_description = f"{niche_desc}\n\n{description}\n\n#contentforge #shorts"

    body = {
        "snippet": {
            "title": title[:100],
            "description": full_description[:5000],
            "tags": tags[:30],
            "categoryId": category_id,
            "defaultLanguage": "en"
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": False,
            "madeForKids": False
        }
    }

    from googleapiclient.http import MediaFileUpload
    media = MediaFileUpload(video_path, mimetype="video/mp4", resumable=True)

    print(f"YouTube руу ачиж байна: {title[:50]}...")
    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media
    )

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"  {int(status.progress() * 100)}% ачиж байна...")

    video_id = response["id"]
    video_url = f"https://youtube.com/shorts/{video_id}"
    print(f"  Амжилттай ачигдлаа! {video_url}")
    return video_url


def generate_title(query, niche="ai_facts"):
    hooks = {
        "ai_facts": [
            f"AI Is Secretly {query}?! 🤯",
            f"You Won't Believe What AI Can Do Now!",
            f"3 AI Facts That Will SHOCK You",
            f"This AI Secret Nobody Tells You",
            f"AI Changed Everything - Here's How"
        ],
        "tech_news": [
            f"Breaking: {query} Changes Everything!",
            f"Just In: This Tech Changes Everything",
            f"The Future Is HERE - {query}",
            f"This Will Change How You See Tech",
            f"Tech Update You CANNOT Miss"
        ],
        "motivational": [
            f"Watch This When You Feel Like Quitting",
            f"The Secret to Never Giving Up",
            f"Your Mind Will Change After This",
            f"1% Better Every Day - Here's How",
            f"The Truth Nobody Tells You"
        ]
    }
    return random.choice(hooks.get(niche, hooks["ai_facts"]))


def generate_tags(query, niche="ai_facts"):
    base = NICHE_TAGS.get(niche, [])
    words = query.lower().split()
    return list(set(base + words))[:30]


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Ашиглахуйц: python upload_youtube.py <video_file> [niche]")
        print("Жишээ: python upload_youtube.py output/video.mp4 ai_facts")
        sys.exit(1)

    video_file = sys.argv[1]
    niche = sys.argv[2] if len(sys.argv) > 2 else "ai_facts"
    title = generate_title(os.path.basename(video_file), niche)
    tags = generate_tags(title, niche)

    upload_video(video_file, title, f"Auto-generated by ContentForge", tags, niche)

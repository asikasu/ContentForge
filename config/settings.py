from dotenv import load_dotenv
import os
from datetime import datetime

load_dotenv()

# API түлхүүрүүд
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
PEXELS_API_KEY = os.getenv("PEXELS_API_KEY")
PIXABAY_API_KEY = os.getenv("PIXABAY_API_KEY")
IA_ACCESS_KEY = os.getenv("IA_ACCESS_KEY")
IA_SECRET_KEY = os.getenv("IA_SECRET_KEY")

NICHE = "AI Facts"
LANGUAGE = "English"

today = datetime.now().weekday()

if today == 6:  # Sunday
    VIDEO_TYPE = "long"
    VIDEO_LENGTH = 480      # 8 минут
    VIDEO_SIZE = (1920, 1080)
else:
    VIDEO_TYPE = "short"
    VIDEO_LENGTH = 45
    VIDEO_SIZE = (1080, 1920)
    # config/settings.py-д түр нэмээд шалгах
print(f"DEBUG: Access Key: {os.getenv('IA_ACCESS_KEY')}")
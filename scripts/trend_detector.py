import json
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))

try:
    from pytrends.request import TrendReq
    HAS_PYTRENDS = True
except ImportError:
    HAS_PYTRENDS = False

try:
    from googleapiclient.discovery import build
    HAS_YT_API = True
except ImportError:
    HAS_YT_API = False

from dotenv import load_dotenv
load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRENDS_FILE = os.path.join(BASE_DIR, "output", "trends.json")

NICHES = {
    "ai_facts": {
        "keywords": [
            "artificial intelligence", "AI facts", "AI technology",
            "ChatGPT", "machine learning", "neural network",
            "deep learning", "AI robot", "AI future", "GPT-5"
        ],
        "hashtags": ["AI", "ArtificialIntelligence", "TechFacts", "AIFacts"],
        "category": "science/technology"
    },
    "tech_news": {
        "keywords": [
            "tech news today", "new technology 2026", "gadgets",
            "iPhone", "SpaceX", "Tesla", "Apple", "Google",
            "Quantum computing", "5G", "blockchain"
        ],
        "hashtags": ["TechNews", "Technology", "Innovation", "FutureTech"],
        "category": "science/technology"
    },
    "motivational": {
        "keywords": [
            "motivation", "success mindset", "self improvement",
            "productivity tips", "discipline", "goal setting",
            "never give up", "mental strength", "daily motivation",
            "life lessons"
        ],
        "hashtags": ["Motivation", "Success", "Mindset", "SelfGrowth"],
        "category": "people/blogs"
    }
}


def get_google_trends(niche_key="ai_facts", geo="", timeframe="now 1-d"):
    if not HAS_PYTRENDS:
        print("pytrends суугаагүй байна. pip install pytrends")
        return []

    niche = NICHES.get(niche_key, NICHES["ai_facts"])
    keywords = niche["keywords"][:5]

    try:
        pytrends = TrendReq(hl="en-US", tz=360)
        pytrends.build_payload(keywords, cat=0, geo=geo, timeframe=timeframe)

        related = pytrends.related_queries()
        rising_topics = []

        for kw in keywords:
            if kw in related:
                rq = related[kw].get("rising")
                if rq is not None:
                    for _, row in rq.iterrows():
                        rising_topics.append({
                            "query": row["query"],
                            "value": int(row["value"]) if str(row["value"]).isdigit() else 1,
                            "source": "google_trends",
                            "niche": niche_key
                        })

        interest = pytrends.interest_over_time()
        if not interest.empty:
            for kw in keywords:
                if kw in interest.columns:
                    recent = interest[kw].tail(3).mean()
                    rising_topics.append({
                        "query": kw,
                        "value": float(recent),
                        "source": "interest_score",
                        "niche": niche_key
                    })

        return rising_topics
    except Exception as e:
        print(f"Google Trends алдаа: {e}")
        return []


def get_youtube_trending(niche_key="ai_facts"):
    api_key = os.getenv("YOUTUBE_API_KEY")
    if not HAS_YT_API or not api_key:
        print("YouTube API key эсвэл google-api-python-client суугаагүй байна")
        return []

    niche = NICHES.get(niche_key, NICHES["ai_facts"])

    try:
        youtube = build("youtube", "v3", developerKey=api_key)
        trending = []

        for kw in niche["keywords"][:3]:
            request = youtube.search().list(
                q=kw,
                part="snippet",
                type="video",
                order="viewCount",
                publishedAfter=(datetime.utcnow() - timedelta(days=7)).isoformat() + "Z",
                maxResults=5
            )
            response = request.execute()

            for item in response.get("items", []):
                stats_req = youtube.videos().list(
                    part="statistics",
                    id=item["id"]["videoId"]
                )
                stats = stats_req.execute()
                if stats["items"]:
                    s = stats["items"][0]["statistics"]
                    views = int(s.get("viewCount", 0))
                    likes = int(s.get("likeCount", 0))
                    trending.append({
                        "query": item["snippet"]["title"],
                        "views": views,
                        "likes": likes,
                        "video_id": item["id"]["videoId"],
                        "source": "youtube_trending",
                        "niche": niche_key
                    })

        return trending
    except Exception as e:
        print(f"YouTube API алдаа: {e}")
        return []


def score_virality(topic):
    score = 0
    source = topic.get("source", "")

    if source == "google_trends":
        value = topic.get("value", 0)
        if isinstance(value, (int, float)):
            score = min(value / 100, 1.0) * 40
    elif source == "interest_score":
        value = topic.get("value", 0)
        score = min(value / 50, 1.0) * 30
    elif source == "youtube_trending":
        views = topic.get("views", 0)
        likes = topic.get("likes", 0)
        if views > 1000000:
            score += 35
        elif views > 100000:
            score += 25
        elif views > 10000:
            score += 15
        if views > 0:
            like_ratio = likes / views
            score += like_ratio * 50

    keywords = ["ai", "robot", "future", "secret", "mind", "money", "success"]
    query = topic.get("query", "").lower()
    for kw in keywords:
        if kw in query:
            score += 5

    topic["virality_score"] = round(score, 2)
    return topic


def detect_trends(niches=None):
    if niches is None:
        niches = list(NICHES.keys())

    all_topics = []
    for niche_key in niches:
        print(f"  Тренд хайж байна: {niche_key}...")
        gt = get_google_trends(niche_key)
        all_topics.extend(gt)
        yt = get_youtube_trending(niche_key)
        all_topics.extend(yt)

    scored = [score_virality(t) for t in all_topics]
    scored.sort(key=lambda x: x.get("virality_score", 0), reverse=True)

    os.makedirs(os.path.dirname(TRENDS_FILE), exist_ok=True)
    with open(TRENDS_FILE, "w", encoding="utf-8") as f:
        json.dump(scored, f, indent=2, ensure_ascii=False)

    print(f"  {len(scored)} тренд олдлоо. Шилдэг: {scored[0]['query'] if scored else 'N/A'}")
    return scored


if __name__ == "__main__":
    trends = detect_trends()
    print("\nШилдэг 5 тренд:")
    for i, t in enumerate(trends[:5]):
        print(f"  {i+1}. [{t.get('virality_score', 0):.1f}] {t['query']} ({t['source']})")

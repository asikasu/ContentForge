import json
import os
import random
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRENDS_FILE = os.path.join(BASE_DIR, "output", "trends.json")
QUEUE_FILE = os.path.join(BASE_DIR, "output", "content_queue.json")
HISTORY_FILE = os.path.join(BASE_DIR, "output", "topic_history.json")

NICHE_PROMPTS = {
    "ai_facts": {
        "hook_style": "shocking/mindblowing",
        "prompt_template": """
Create a viral YouTube Shorts script about this AI topic.

Topic: {topic}
Style: Mind-blowing facts, "Did you know?" format
Hook: First 3 seconds must be shocking
Length: {length} seconds
Language: {language}

Rules:
- Start with a hook like "Did you know..." or "AI can now..."
- One main fact per video
- End with a call to action
- Use simple, engaging language
"""
    },
    "tech_news": {
        "hook_style": "breaking_news",
        "prompt_template": """
Create a viral YouTube Shorts script about this tech news.

Topic: {topic}
Style: Breaking news, urgent tone
Hook: First 3 seconds must create urgency
Length: {length} seconds
Language: {language}

Rules:
- Start with "Breaking:" or "Just in:" or "This changes everything:"
- Explain why it matters
- Keep it short and punchy
- End with "Follow for more tech updates"
"""
    },
    "motivational": {
        "hook_style": "emotional",
        "prompt_template": """
Create a viral YouTube Shorts script about this motivational topic.

Topic: {topic}
Style: Deep, emotional, thought-provoking
Hook: First 3 seconds must hit emotionally
Length: {length} seconds
Language: {language}

Rules:
- Start with a powerful statement or question
- Tell a mini story or give one key insight
- Use emotional language
- End with an inspiring call to action
"""
    }
}


def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_history(history):
    os.makedirs(os.path.dirname(HISTORY_FILE), exist_ok=True)
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)


def pick_topic(max_score_gap=20, cooldown_hours=24):
    FALLBACK_TOPICS = [
        {"query": "AI will replace these jobs in 2026", "niche": "ai_facts", "virality_score": 35, "source": "fallback"},
        {"query": "ChatGPT secrets nobody tells you", "niche": "ai_facts", "virality_score": 38, "source": "fallback"},
        {"query": "AI robots that look human", "niche": "ai_facts", "virality_score": 40, "source": "fallback"},
        {"query": "mind-blowing AI facts 2026", "niche": "ai_facts", "virality_score": 36, "source": "fallback"},
        {"query": "iPhone 17 release date confirmed", "niche": "tech_news", "virality_score": 42, "source": "fallback"},
        {"query": "SpaceX Mars mission update", "niche": "tech_news", "virality_score": 44, "source": "fallback"},
        {"query": "Quantum computer breaks encryption", "niche": "tech_news", "virality_score": 41, "source": "fallback"},
        {"query": "Tesla robotaxi latest news", "niche": "tech_news", "virality_score": 39, "source": "fallback"},
        {"query": "5 habits that will change your life", "niche": "motivational", "virality_score": 37, "source": "fallback"},
        {"query": "why most people fail at success", "niche": "motivational", "virality_score": 43, "source": "fallback"},
        {"query": "the discipline myth nobody talks about", "niche": "motivational", "virality_score": 40, "source": "fallback"},
        {"query": "how to stay motivated every day", "niche": "motivational", "virality_score": 36, "source": "fallback"},
    ]

    trends = []
    if os.path.exists(TRENDS_FILE):
        try:
            with open(TRENDS_FILE, "r", encoding="utf-8") as f:
                trends = json.load(f)
        except (json.JSONDecodeError, Exception):
            trends = []

    if not trends:
        print("Тренд файл хоосон. Fallback сэдвүүд ашиглана.")
        trends = FALLBACK_TOPICS

    history = load_history()
    recent_queries = set()
    for h in history:
        h_time = datetime.fromisoformat(h["timestamp"])
        if (datetime.now() - h_time).total_seconds() < cooldown_hours * 3600:
            recent_queries.add(h["query"].lower())

    available = [t for t in trends if t["query"].lower() not in recent_queries]

    if not available:
        print("Бүх трендийг ашигласан байна. cooldown хүлээнэ үү.")
        available = trends[:5]

    niche_votes = {}
    for t in available:
        niche = t.get("niche", "ai_facts")
        niche_votes[niche] = niche_votes.get(niche, 0) + t.get("virality_score", 1)

    best_niche = max(niche_votes, key=niche_votes.get) if niche_votes else "ai_facts"
    niche_topics = [t for t in available if t.get("niche") == best_niche]

    if not niche_topics:
        niche_topics = available

    top_score = niche_topics[0].get("virality_score", 0)
    competitive = [t for t in niche_topics if top_score - t.get("virality_score", 0) < max_score_gap]

    chosen = random.choice(competitive) if len(competitive) > 1 else niche_topics[0]

    history.append({
        "query": chosen["query"],
        "niche": chosen.get("niche"),
        "virality_score": chosen.get("virality_score", 0),
        "timestamp": datetime.now().isoformat()
    })
    save_history(history[-100:])

    return chosen


def add_to_queue(topic, video_type="short"):
    queue = []
    if os.path.exists(QUEUE_FILE):
        with open(QUEUE_FILE, "r", encoding="utf-8") as f:
            queue = json.load(f)

    niche = topic.get("niche", "ai_facts")
    prompt_data = NICHE_PROMPTS.get(niche, NICHE_PROMPTS["ai_facts"])

    entry = {
        "id": len(queue) + 1,
        "query": topic["query"],
        "niche": niche,
        "virality_score": topic.get("virality_score", 0),
        "source": topic.get("source", "manual"),
        "video_type": video_type,
        "prompt": prompt_data["prompt_template"].format(
            topic=topic["query"],
            length=45 if video_type == "short" else 480,
            language="English"
        ),
        "status": "queued",
        "created_at": datetime.now().isoformat(),
        "completed_at": None
    }

    queue.append(entry)
    os.makedirs(os.path.dirname(QUEUE_FILE), exist_ok=True)
    with open(QUEUE_FILE, "w", encoding="utf-8") as f:
        json.dump(queue, f, indent=2, ensure_ascii=False)

    print(f"  Queue-д нэмэгдлээ: #{entry['id']} - {topic['query']}")
    return entry


def get_next_from_queue():
    if not os.path.exists(QUEUE_FILE):
        return None

    with open(QUEUE_FILE, "r", encoding="utf-8") as f:
        queue = json.load(f)

    for item in queue:
        if item["status"] == "queued":
            return item

    return None


def update_queue_status(item_id, status):
    if not os.path.exists(QUEUE_FILE):
        return

    with open(QUEUE_FILE, "r", encoding="utf-8") as f:
        queue = json.load(f)

    for item in queue:
        if item["id"] == item_id:
            item["status"] = status
            if status == "completed":
                item["completed_at"] = datetime.now().isoformat()
            break

    with open(QUEUE_FILE, "w", encoding="utf-8") as f:
        json.dump(queue, f, indent=2, ensure_ascii=False)


def show_queue():
    if not os.path.exists(QUEUE_FILE):
        print("Queue хоосон байна.")
        return

    with open(QUEUE_FILE, "r", encoding="utf-8") as f:
        queue = json.load(f)

    statuses = {"queued": 0, "processing": 0, "completed": 0, "failed": 0}
    for item in queue:
        statuses[item["status"]] = statuses.get(item["status"], 0) + 1

    print(f"\nQueue: {len(queue)} нийт | "
          f"Хүлээж байгаа: {statuses['queued']} | "
          f"Дууссан: {statuses['completed']} | "
          f"Алдаатай: {statuses['failed']}")

    for item in queue[-5:]:
        status_icon = {"queued": "[ ]", "completed": "[x]", "failed": "[!]", "processing": "[...]"}
        icon = status_icon.get(item["status"], "[?]")
        print(f"  {icon} #{item['id']} [{item['niche']}] {item['query'][:50]}")


if __name__ == "__main__":
    show_queue()
    print("\n--- Дараагийн сэдэв сонгох ---")
    topic = pick_topic()
    if topic:
        print(f"Сонгосон: {topic['query']} (score: {topic.get('virality_score', 0):.1f})")
        add_to_queue(topic)
        show_queue()

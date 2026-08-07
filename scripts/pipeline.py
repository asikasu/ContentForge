"""
ContentForge Pipeline: Trend → Script → Voice → Video → Upload
Autonomouse ажиллахуйц бүрэн pipeline
"""
import os
import sys
import json
import time
import subprocess
import traceback
from datetime import datetime
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))
SCRIPTS_DIR = os.path.join(BASE_DIR, "scripts")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
LOG_FILE = os.path.join(OUTPUT_DIR, "pipeline.log")

os.makedirs(OUTPUT_DIR, exist_ok=True)


def log(msg, level="INFO"):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] [{level}] {msg}"
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def run_step(step_name, script_name, args=None):
    log(f"=== Алхам эхэлж байна: {step_name} ===")
    script_path = os.path.join(SCRIPTS_DIR, script_name)
    cmd = [sys.executable, script_path] + (args or [])

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.stdout:
            for line in result.stdout.strip().split("\n")[-5:]:
                log(f"  {line}")
        if result.returncode != 0:
            log(f"  Алдаа: {result.stderr[-500:] if result.stderr else 'unknown'}", "ERROR")
            return False
        return True
    except subprocess.TimeoutExpired:
        log(f"  {step_name} хугацаа дууслаа (300с)", "ERROR")
        return False
    except Exception as e:
        log(f"  Алдаа: {e}", "ERROR")
        return False


def detect_trends():
    log("1/5 Тренд мэдрэх...")
    return run_step("Тренд мэдрэх", "trend_detector.py")


def pick_best_topic():
    log("2/5 Шилдэг сэдэв сонгох...")
    sys.path.insert(0, SCRIPTS_DIR)
    from topic_picker import pick_topic, add_to_queue

    topic = pick_topic()
    if not topic:
        log("Сэдэв олдсонгүй!", "ERROR")
        return None

    log(f"  Сонгосон: {topic['query']} (score: {topic.get('virality_score', 0):.1f})")
    entry = add_to_queue(topic)
    return entry


def generate_script(topic):
    log("3/5 Скрипт бичих...")
    if not topic:
        return None

    prompt = topic.get("prompt", f"Create a viral YouTube Shorts script about: {topic['query']}")
    niche = topic.get("niche", "ai_facts")
    script_file = os.path.join(OUTPUT_DIR, f"script_{topic['id']}.txt")

    api_key = os.getenv("GEMINI_API_KEY")
    if api_key:
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel("gemini-2.0-flash")
            response = model.generate_content(prompt)
            script_text = response.text
            with open(script_file, "w", encoding="utf-8") as f:
                f.write(script_text)
            log(f"  Скрипт бичигдлээ (Gemini): {script_file}")
            return script_text
        except Exception as e:
            log(f"  Gemini алдаа, template ашиглана: {str(e)[:80]}", "WARN")

    log("  Template-based скрипт бичиж байна...")
    from script_generator import generate_script as gen_template, generate_title
    script_text = gen_template(niche)
    with open(script_file, "w", encoding="utf-8") as f:
        f.write(script_text)
    log(f"  Скрипт бичигдлээ (Template): {script_file}")
    return script_text


def generate_voice(script_text, topic):
    log("4/5 Дуу үүсгэх...")
    if not script_text:
        return None

    niche = topic.get("niche", "ai_facts") if topic else "ai_facts"
    voice_id = {
        "ai_facts": "en-US-GuyNeural",
        "tech_news": "en-US-ChristopherNeural",
        "motivational": "en-US-AndrewNeural"
    }.get(niche, "en-US-GuyNeural")

    voice_file = os.path.join(OUTPUT_DIR, f"voice_{topic['id']}.mp3")
    script_file = os.path.join(OUTPUT_DIR, f"script_{topic['id']}.txt")

    with open(script_file, "w", encoding="utf-8") as f:
        f.write(script_text)

    cmd = [
        sys.executable,
        os.path.join(SCRIPTS_DIR, "generate_voice.py"),
        "--text", script_text,
        "--voice", voice_id,
        "--output", voice_file
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if os.path.exists(voice_file):
            log(f"  Дуу үүсгэгдлээ: {voice_file}")
            return voice_file
        log(f"  Дуу файл үүсээгүй. Fallback ашиглана.", "WARN")
        return voice_file
    except Exception as e:
        log(f"  Дуу алдаа: {e}", "ERROR")
        return None


def generate_video(script_text, voice_file, topic):
    log("5/5 Видео бүтээх...")
    if not voice_file:
        return None

    video_file = os.path.join(OUTPUT_DIR, f"video_{topic['id']}.mp4")

    cmd = [
        sys.executable,
        os.path.join(SCRIPTS_DIR, "generate_video.py"),
        "--script", os.path.join(OUTPUT_DIR, f"script_{topic['id']}.txt"),
        "--audio", voice_file,
        "--output", video_file,
        "--niche", topic.get("niche", "ai_facts")
    ]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
        if os.path.exists(video_file):
            log(f"  Видео бүтээгдлээ: {video_file}")
            return video_file
        log(f"  Видео үүсээгүй!", "ERROR")
        if result.stderr:
            log(f"  {result.stderr[-300:]}", "ERROR")
        return None
    except Exception as e:
        log(f"  Видео алдаа: {e}", "ERROR")
        return None


def upload_to_youtube(video_file, topic):
    if not video_file or not os.path.exists(video_file):
        return None

    api_key = os.getenv("YOUTUBE_API_KEY")
    if not api_key:
        log("YOUTUBE_API_KEY байхгүй. Upload алгасана.", "WARN")
        return None

    token_file = os.path.join(BASE_DIR, ".yt_token.json")
    if not os.path.exists(token_file):
        log("YouTube OAuth token байхгүй. Upload алгасана.", "WARN")
        log("  Эхлээд ажиллуулна уу: python scripts/upload_youtube.py <any_video>", "WARN")
        return None

    niche = topic.get("niche", "ai_facts")
    query = topic.get("query", "amazing")

    sys.path.insert(0, SCRIPTS_DIR)
    from upload_youtube import upload_video, generate_title, generate_tags

    title = generate_title(query, niche)
    tags = generate_tags(query, niche)
    description = f"Auto-generated by ContentForge\nTopic: {query}\nNiche: {niche}"

    try:
        url = upload_video(video_file, title, description, tags, niche)
        return url
    except Exception as e:
        log(f"YouTube upload алдаа: {e}", "ERROR")
        return None


def run_pipeline(only_trending=False):
    start_time = time.time()
    log("=" * 60)
    log("ContentForge Pipeline эхэлж байна")
    log("=" * 60)

    if not detect_trends():
        log("Тренд мэдэрэлд алдаа гарлаа. Pipeline зогссон.", "ERROR")
        return

    topic = pick_best_topic()
    if not topic:
        log("Сэдэв сонголтод алдаа гарлаа.", "ERROR")
        return

    if only_trending:
        log("Тренд мэдрэлт дууслаа. (only_trending=True)")
        return

    script_text = generate_script(topic)
    voice_file = generate_voice(script_text, topic)
    video_file = generate_video(script_text, voice_file, topic)
    upload_url = upload_to_youtube(video_file, topic)

    elapsed = time.time() - start_time
    log("=" * 60)
    log(f"Pipeline дууслаа ({elapsed:.1f} секунд)")
    log(f"  Сэдэв: {topic['query']}")
    log(f"  Видео: {video_file}")
    log(f"  YouTube: {upload_url or 'амжилтгүй'}")
    log("=" * 60)

    result = {
        "topic": topic["query"],
        "niche": topic.get("niche"),
        "virality_score": topic.get("virality_score"),
        "video_file": video_file,
        "youtube_url": upload_url,
        "elapsed_seconds": round(elapsed, 1),
        "timestamp": datetime.now().isoformat()
    }

    history_file = os.path.join(OUTPUT_DIR, "pipeline_history.json")
    history = []
    if os.path.exists(history_file):
        with open(history_file, "r") as f:
            history = json.load(f)
    history.append(result)
    with open(history_file, "w") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="ContentForge Pipeline")
    parser.add_argument("--only-trending", action="store_true", help="Тренд мэдрэх л хийх")
    parser.add_argument("--count", type=int, default=1, help="Хичээн видео үүсгэх (default: 1)")
    args = parser.parse_args()

    for i in range(args.count):
        if i > 0:
            log(f"\n--- Дараагийн видео ({i+1}/{args.count}) ---")
            time.sleep(5)
        run_pipeline(only_trending=args.only_trending)

"""
ContentForge Auto-Scheduler
Өдөр бүр автоматаар контент үүсгэх
"""
import os
import sys
import json
import time
import signal
import subprocess
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(BASE_DIR, "scripts")
SCHEDULER_FILE = os.path.join(BASE_DIR, "output", "scheduler_state.json")
LOG_FILE = os.path.join(BASE_DIR, "output", "scheduler.log")

os.makedirs(os.path.join(BASE_DIR, "output"), exist_ok=True)

running = True


def signal_handler(sig, frame):
    global running
    running = False
    print("\nScheduler зогсож байна...")


signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)


def log(msg):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{timestamp}] {msg}"
    print(line)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def load_state():
    if os.path.exists(SCHEDULER_FILE):
        with open(SCHEDULER_FILE, "r") as f:
            return json.load(f)
    return {
        "last_run": None,
        "total_runs": 0,
        "videos_today": 0,
        "date": datetime.now().strftime("%Y-%m-%d"),
        "intervals": []
    }


def save_state(state):
    with open(SCHEDULER_FILE, "w") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)


def get_daily_schedule():
    return {
        "videos_per_day": 3,
        "intervals": [
            {"time": "09:00", "niche": "ai_facts", "priority": "high"},
            {"time": "14:00", "niche": "tech_news", "priority": "medium"},
            {"time": "20:00", "niche": "motivational", "priority": "medium"}
        ],
        "enabled": True
    }


def should_run_now(schedule, state):
    now = datetime.now()
    current_time = now.strftime("%H:%M")
    today = now.strftime("%Y-%m-%d")

    if state.get("date") != today:
        state["date"] = today
        state["videos_today"] = 0

    if state["videos_today"] >= schedule["videos_per_day"]:
        return False, None

    for interval in schedule["intervals"]:
        if interval["time"] == current_time:
            last = state.get("last_run")
            if last:
                last_dt = datetime.fromisoformat(last)
                if (now - last_dt).total_seconds() < 1800:
                    continue
            return True, interval

    return False, None


def run_pipeline_for_niche(niche):
    pipeline_script = os.path.join(SCRIPTS_DIR, "pipeline.py")
    cmd = [sys.executable, pipeline_script]

    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
        if result.returncode == 0:
            log(f"  Pipeline амжилттай ({niche})")
            return True
        else:
            log(f"  Pipeline алдаа ({niche}): {result.stderr[-200:] if result.stderr else 'unknown'}")
            return False
    except subprocess.TimeoutExpired:
        log(f"  Pipeline хугацаа дууслаа ({niche})")
        return False
    except Exception as e:
        log(f"  Pipeline алдаа: {e}")
        return False


def start_scheduler():
    schedule = get_daily_schedule()
    state = load_state()

    log("=" * 50)
    log("ContentForge Scheduler эхэлж байна")
    log(f"  Өдөрт: {schedule['videos_per_day']} видео")
    for item in schedule["intervals"]:
        log(f"  {item['time']} - {item['niche']}")
    log("=" * 50)

    while running:
        should, interval = should_run_now(schedule, state)
        if should and interval:
            log(f"\n{'='*40}")
            log(f"Видео үүсгэж байна: {interval['niche']} ({interval['time']})")

            success = run_pipeline_for_niche(interval["niche"])
            state["total_runs"] += 1
            state["videos_today"] += 1
            state["last_run"] = datetime.now().isoformat()
            state["intervals"].append({
                "time": interval["time"],
                "niche": interval["niche"],
                "success": success,
                "timestamp": datetime.now().isoformat()
            })
            save_state(state)

        time.sleep(30)

    log("Scheduler зогслолоо.")
    save_state(state)


def show_status():
    state = load_state()
    schedule = get_daily_schedule()

    today = datetime.now().strftime("%Y-%m-%d")
    if state.get("date") != today:
        state["videos_today"] = 0

    print("\n" + "=" * 50)
    print("ContentForge Scheduler Status")
    print("=" * 50)
    print(f"  Нийт ажиллуулалт: {state['total_runs']}")
    print(f"  Өнөөдрийн видео: {state['videos_today']}/{schedule['videos_per_day']}")
    print(f"  Сүүлд ажилласан: {state.get('last_run', 'Байхгүй')}")
    print(f"  Хувиар:")
    for item in schedule["intervals"]:
        print(f"    {item['time']} - {item['niche']}")
    print("=" * 50)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "status":
        show_status()
    else:
        start_scheduler()

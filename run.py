"""
ContentForge - AI Автомат Контент Үүсгэх систем
Usage: python run.py <command>
"""
import sys
import os

# Windows terminals frequently default to a legacy code page.  Keep Mongolian
# CLI output deterministic without changing the user's global console setting.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "scripts"))

def main():
    if len(sys.argv) < 2:
        print("""
╔══════════════════════════════════════════════════════╗
║           ContentForge - AI Content Automation       ║
╚══════════════════════════════════════════════════════╝

Ашиглахуйц: python run.py <command>

  pipeline     - Бүрэн pipeline (тренд→скрипт→дуу→видео; publish хийхгүй)
  trends       - Тренд мэдэрэх
  pick         - Шилдэг сэдэв сонгох
  queue        - Queue харах
  schedule     - Автомат хувиар (өдөрт 3 видео)
  schedule-status - Scheduler-ийн төлөв
  upload       - Аюулгүй publishing service-ээр approval авсны дараа ашиглана
  help         - Тусламж

Жишээ:
  python run.py pipeline          # Нэг видео бүтээх
  python run.py schedule          # Автомат хувиар ажиллуулах
  python run.py trends            # Зөвхөн тренд шалгах
  python run.py queue             # Queue харах
        """)
        return

    cmd = sys.argv[1].lower()

    if cmd == "pipeline":
        from scripts.pipeline import run_pipeline
        run_pipeline()

    elif cmd == "trends":
        from scripts.trend_detector import detect_trends
        trends = detect_trends()
        print(f"\n{len(trends)} тренд олдлоо. Шилдэг 5:")
        for i, t in enumerate(trends[:5]):
            print(f"  {i+1}. [{t.get('virality_score', 0):.1f}] {t['query']} ({t['source']})")

    elif cmd == "pick":
        from scripts.topic_picker import pick_topic, add_to_queue
        topic = pick_topic()
        if topic:
            print(f"Сонгосон: {topic['query']} (score: {topic.get('virality_score', 0):.1f})")
            add_to_queue(topic)
        else:
            print("Сэдэв олдсонгүй!")

    elif cmd == "queue":
        from scripts.topic_picker import show_queue
        show_queue()

    elif cmd in ("schedule", "scheduler"):
        from scripts.scheduler import start_scheduler
        start_scheduler()

    elif cmd == "schedule-status":
        from scripts.scheduler import show_status
        show_status()

    elif cmd == "upload":
        if len(sys.argv) < 3:
            print("Ашиглахуйц: python run.py upload <video_file> [niche]")
            return
        print("Шууд upload хаалттай. PublicationRequest + хүний approval ашиглана уу.")

    elif cmd == "help":
        print("Тусламж: python run.py <command>")
        print("pipeline | trends | pick | queue | schedule | upload")

    else:
        print(f"Тодорхойгүй тушаал: {cmd}")
        print("Тусламж: python run.py help")


if __name__ == "__main__":
    main()

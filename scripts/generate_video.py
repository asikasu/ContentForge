import os
import sys
import random
import requests
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(BASE_DIR, ".env"))


def download_pexels_video(query, output_path, count=1):
    api_key = os.getenv("PEXELS_API_KEY")
    if not api_key:
        return None

    try:
        url = "https://api.pexels.com/videos/search"
        headers = {"Authorization": api_key}
        params = {"query": query, "per_page": count, "size": "small"}

        resp = requests.get(url, headers=headers, params=params, timeout=30)
        if resp.status_code != 200:
            return None

        data = resp.json()
        if not data.get("videos"):
            return None

        video = data["videos"][0]
        files = sorted(video.get("video_files", []), key=lambda x: x.get("height", 0))
        small_files = [f for f in files if f.get("height", 0) <= 720]
        if small_files:
            download_url = small_files[0]["link"]
        elif files:
            download_url = files[0]["link"]
        else:
            return None

        vid_resp = requests.get(download_url, timeout=60)
        if vid_resp.status_code == 200:
            with open(output_path, "wb") as f:
                f.write(vid_resp.content)
            print(f"Pexels видео татагдлаа: {output_path}")
            return output_path
    except Exception as e:
        print(f"Pexels алдаа: {e}")
    return None


def create_solid_bg(output_path, duration=60, color=(10, 10, 30)):
    try:
        from moviepy import ColorClip
        clip = ColorClip(size=(1080, 1920), color=color, duration=duration)
        clip.write_videofile(output_path, fps=24, codec="libx264", logger=None)
        print(f"Solid background үүсгэгдлээ: {output_path}")
        return output_path
    except Exception as e:
        print(f"Background алдаа: {e}")
        return None


def get_bg_video(niche, duration=60):
    assets_dir = os.path.join(BASE_DIR, "assets", "bg_videos")
    os.makedirs(assets_dir, exist_ok=True)

    existing = [f for f in os.listdir(assets_dir) if f.endswith((".mp4", ".mov", ".avi"))]
    if existing:
        return os.path.join(assets_dir, random.choice(existing))

    queries = {
        "ai_facts": "technology abstract digital",
        "tech_news": "technology futuristic city",
        "motivational": "nature sunrise landscape"
    }
    query = queries.get(niche, "abstract background")

    cache_file = os.path.join(assets_dir, f"cached_{niche}.mp4")
    if os.path.exists(cache_file):
        return cache_file

    result = download_pexels_video(query, cache_file)
    if result:
        return result

    fallback = os.path.join(assets_dir, "solid_bg.mp4")
    if not os.path.exists(fallback):
        create_solid_bg(fallback, duration=120)
    return fallback


def generate(audio_file, output_file, script_file=None, niche="ai_facts"):
    from moviepy import VideoFileClip, AudioFileClip, TextClip, CompositeVideoClip

    if not audio_file or not os.path.exists(audio_file):
        print(f"Аудио файл олдсонгүй: {audio_file}")
        return None

    bg_video_path = get_bg_video(niche)
    if not bg_video_path or not os.path.exists(bg_video_path):
        print("Background видео олдсонгүй!")
        return None

    print("Файлуудыг уншиж байна...")
    audio = AudioFileClip(audio_file)
    video = VideoFileClip(bg_video_path)

    target_duration = audio.duration + 0.5
    if video.duration < target_duration:
        from moviepy import concatenate_videoclips
        repeats = int(target_duration / video.duration) + 1
        video = concatenate_videoclips([video] * repeats)
    video = video.subclipped(0, target_duration)

    video = video.resized(height=1920)
    video = video.cropped(x_center=video.w / 2, width=1080)

    final = video.with_audio(audio)

    os.makedirs(os.path.dirname(output_file) if os.path.dirname(output_file) else ".", exist_ok=True)

    print("Видеог боловсруулж байна...")
    final.write_videofile(output_file, fps=24, codec="libx264", audio_codec="aac", logger=None)
    print(f"Амжилттай! Видео: {output_file}")
    return output_file


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--audio", type=str, help="Audio file path")
    parser.add_argument("--output", type=str, help="Output video path")
    parser.add_argument("--script", type=str, help="Script text file")
    parser.add_argument("--niche", type=str, default="ai_facts", help="Content niche")
    args = parser.parse_args()

    audio = args.audio or os.path.join(BASE_DIR, "output", "voice.mp3")
    output = args.output or os.path.join(BASE_DIR, "output", "video.mp4")

    generate(audio, output, args.script, args.niche)

import os
import sys
from moviepy import *

# Төслийн үндсэн хавтсыг (ContentForge) тодорхойлох
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Файлуудын байршил
audio_path = os.path.join(BASE_DIR, "output", "voice.mp3")
# Энд видеоныхоо нэрийг шалгаарай (жишээ нь: test.mp4)
video_path = os.path.join(BASE_DIR, "assets", "bg_videos", "your_video.mp4")
output_path = os.path.join(BASE_DIR, "output", "video.mp4")

def generate():
    # 1. Файлууд байгаа эсэхийг шалгах (Энд алдаа гарвал танд хэлнэ)
    if not os.path.exists(audio_path):
        print(f"Алдаа: Аудио файл олдсонгүй: {audio_path}")
        return
    if not os.path.exists(video_path):
        print(f"АЛДАА: Видео файл олдсонгүй!")
        print(f"Та энэ замд видео байгаа эсэхийг шалгана уу: {video_path}")
        return

    # 2. Видео болон аудиог дуудах
    print("Файлуудыг уншиж байна...")
    audio = AudioFileClip(audio_path)
    video = VideoFileClip(video_path)

    # 3. Видеог аудионы урттай тааруулах
    if video.duration < audio.duration:
        video = video.loop(duration=audio.duration)
    else:
        video = video.subclip(0, audio.duration)

    # 4. Видеог босоо болгох (Resize & Crop)
    video = video.resize(height=1920)
    video = video.crop(x_center=video.w/2, width=1080)

    # 5. Аудиог видеотой холбох
    final_video = video.with_audio(audio)

    # 6. Видеог хадгалах
    print("Видеог боловсруулж байна (энэ нь хэсэг хугацаа авна)...")
    final_video.write_videofile(
        output_path,
        fps=24,
        codec="libx264",
        audio_codec="aac"
    )
    
    print(f"Амжилттай! Видео энд хадгалагдлаа: {output_path}")

if __name__ == "__main__":
    generate()
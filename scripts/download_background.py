import requests
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def download_background(url, filename="ai_background.mp4"):
    output_path = os.path.join(BASE_DIR, "assets", "bg_videos", filename)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    print(f"Татаж байна: {url}")
    response = requests.get(url, stream=True)
    response.raise_for_status()

    with open(output_path, "wb") as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)

    print(f"Амжилттай! Хадгалсан: {output_path}")
    return output_path

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        download_background(sys.argv[1])
    else:
        print("Ашиглалт: python download_background.py <VIDEO_URL>")

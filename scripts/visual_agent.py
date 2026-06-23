import internetarchive as ia
import os
import sys

# Төслийн замаа тохируулах
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)

# .env-ээс шууд унших шаардлагагүй, 
# учир нь 'ia configure' нь тохиргоог системийн хавтас руу бичсэн.
# Хэрэв шууд ашиглах бол:
def fetch_background_video(query="AI technology"):
    print(f"Internet Archive-аас '{query}' сэдвээр видео хайж байна...")
    
    # Хайлт хийх
    search = ia.search_items(f'title:({query}) AND mediatype:movies')
    
    # Эхний үр дүнг авах
    result = next(search, None)
    if result:
        item = ia.get_item(result['identifier'])
        # .mp4 файл хайх
        files = [f for f in item.get_files() if f.name.endswith('.mp4')]
        if files:
            download_path = os.path.join(BASE_DIR, "assets", "bg_videos", "bg_video.mp4")
            files[0].download(download_path)
            print(f"Амжилттай татагдлаа!")
        else:
            print("Видео файл олдсонгүй.")

if __name__ == "__main__":
    fetch_background_video("AI technology")
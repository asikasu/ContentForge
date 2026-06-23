response = requests.get(url)

with open("ai_background.mp4","wb") as f:
    f.write(response.content)
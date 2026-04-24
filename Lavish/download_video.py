import requests

# Free barbershop video (working URL)
video_url = "https://www.learningcontainer.com/wp-content/uploads/2020/05/sample-mp4-file.mp4"

# Create folder if not exists
import os
os.makedirs('static/images', exist_ok=True)

# Download video
print("📥 Downloading video...")
response = requests.get(video_url, stream=True)

with open('static/images/video.mp4', 'wb') as file:
    for chunk in response.iter_content(chunk_size=8192):
        file.write(chunk)

print("✅ Video downloaded successfully!")
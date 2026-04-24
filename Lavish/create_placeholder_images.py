# create_placeholder_images.py
from PIL import Image, ImageDraw
import os

# Create static/images folder if not exists
os.makedirs('static/images', exist_ok=True)

colors = ['#a855f7', '#7e22ce', '#c084fc', '#9333ea', '#6b21a5', '#581c87']
titles = ['Salon Interior', 'Haircut', 'Beard Grooming', 'Premium Service', 'Styling', 'Relaxation']

for i, (color, title) in enumerate(zip(colors, titles), 1):
    img = Image.new('RGB', (800, 600), color=color)
    draw = ImageDraw.Draw(img)
    draw.text((300, 280), title, fill='white')
    img.save(f'static/images/salon{i}.jpg')
    print(f"✅ Created salon{i}.jpg")

print("🎉 All placeholder images created!")
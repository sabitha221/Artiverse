import os
import math
import random
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

IMAGES_DIR = os.path.join(os.path.dirname(__file__), 'static', 'images')
UPLOADS_DIR = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
os.makedirs(IMAGES_DIR, exist_ok=True)
os.makedirs(UPLOADS_DIR, exist_ok=True)

def create_artwork(filename, width=800, height=1000, theme="gold_cyber"):
    img = Image.new("RGB", (width, height), "#0d0d12")
    draw = ImageDraw.Draw(img)

    if theme == "gold_cyber":
        # Dark cyberpunk neon gold background
        for y in range(height):
            r = int(13 + (y / height) * 20)
            g = int(13 + (y / height) * 15)
            b = int(18 + (y / height) * 35)
            draw.line([(0, y), (width, y)], fill=(r, g, b))
        
        # Glowing golden orb
        cx, cy = width // 2, height // 3
        for r in range(220, 0, -5):
            alpha = int(255 * (1 - r / 220))
            color = (255, int(180 + (r/220)*75), int(20 + (r/220)*50))
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=2)
        
        # Floating geometric neon lines
        for i in range(12):
            x1 = random.randint(50, width - 50)
            y1 = random.randint(100, height - 100)
            x2 = x1 + random.randint(-200, 200)
            y2 = y1 + random.randint(-150, 150)
            draw.line([(x1, y1), (x2, y2)], fill="#FFD700" if i % 2 == 0 else "#9B51E0", width=3)
            draw.ellipse([x1-6, y1-6, x1+6, y1+6], fill="#F5B041")

    elif theme == "anime_sunset":
        # Warm sunset gradients
        for y in range(height):
            ratio = y / height
            r = int(255 * (1 - ratio) + 30 * ratio)
            g = int(100 * (1 - ratio) + 15 * ratio)
            b = int(140 * (1 - ratio) + 40 * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b))
        
        # Giant glowing sun
        draw.ellipse([width//2 - 180, height//2 - 250, width//2 + 180, height//2 + 110], fill="#FFE082")
        
        # Silhouette mountains
        points = [(0, height)]
        for x in range(0, width + 50, 50):
            h = height - 150 - int(math.sin(x*0.015) * 80 + math.cos(x*0.005) * 60)
            points.append((x, h))
        points.append((width, height))
        draw.polygon(points, fill="#1A0C27")

    elif theme == "pencil_dream":
        # Sketchy dark monochrome paper with gold ink
        draw.rectangle([0, 0, width, height], fill="#141419")
        for i in range(250):
            x1 = random.randint(0, width)
            y1 = random.randint(0, height)
            x2 = x1 + random.randint(-60, 60)
            y2 = y1 + random.randint(-60, 60)
            color = random.choice(["#2D2D38", "#4A4A5A", "#FFD700", "#C0C0C0"])
            draw.line([(x1, y1), (x2, y2)], fill=color, width=1)
        
        # Central sketch figure outline
        cx, cy = width // 2, height // 2
        draw.ellipse([cx-150, cy-150, cx+150, cy+150], outline="#FFD700", width=4)
        draw.polygon([(cx, cy-180), (cx-130, cy+100), (cx+130, cy+100)], outline="#E0E0E0", width=2)

    elif theme == "concept_landscape":
        # Sci-fi emerald gold landscape
        for y in range(height):
            ratio = y / height
            r = int(10 + 20 * ratio)
            g = int(40 + 80 * ratio)
            b = int(50 + 60 * ratio)
            draw.line([(0, y), (width, y)], fill=(r, g, b))
        
        # Floating crystal structures
        cx = width // 2
        crystal = [(cx, 180), (cx + 120, 450), (cx, 750), (cx - 120, 450)]
        draw.polygon(crystal, fill="#00E5FF", outline="#FFD700")
        draw.line([(cx, 180), (cx, 750)], fill="#FFFFFF", width=2)

    elif theme == "3d_abstract":
        # 3D fluid mesh rendering simulation
        draw.rectangle([0, 0, width, height], fill="#0A0A0E")
        for r in range(350, 50, -25):
            cx = width // 2 + int(math.sin(r * 0.05) * 60)
            cy = height // 2 + int(math.cos(r * 0.05) * 60)
            col = (int(255 - r*0.4), int(150 + r*0.2), int(255 * (r/350)))
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=None, outline=col, width=4)

    elif theme == "oil_portrait":
        # Rich impasto palette
        for y in range(height):
            r = int(40 + math.sin(y*0.01)*20)
            g = int(25 + math.cos(y*0.01)*15)
            b = int(35 + math.sin(y*0.02)*25)
            draw.line([(0, y), (width, y)], fill=(r, g, b))
        
        # Swirls
        for _ in range(80):
            x = random.randint(100, width-100)
            y = random.randint(100, height-100)
            rx = random.randint(30, 120)
            ry = random.randint(20, 80)
            draw.ellipse([x-rx, y-ry, x+rx, y+ry], fill=random.choice(["#E5A93C", "#C0392B", "#8E44AD", "#2980B9"]))

    filepath = os.path.join(IMAGES_DIR, filename)
    img.save(filepath, quality=92)
    return f"/static/images/{filename}"

def generate_all():
    print("Generating artwork images...")
    artworks = [
        ("art_cyberpunk_city.jpg", 800, 1000, "gold_cyber"),
        ("art_neon_samurai.jpg", 800, 1100, "gold_cyber"),
        ("art_sunset_voyage.jpg", 900, 900, "anime_sunset"),
        ("art_celestial_gaze.jpg", 800, 1050, "pencil_dream"),
        ("art_emerald_citadel.jpg", 850, 1100, "concept_landscape"),
        ("art_quantum_sphere.jpg", 900, 900, "3d_abstract"),
        ("art_velvet_portrait.jpg", 800, 1000, "oil_portrait"),
        ("art_cosmic_wanderer.jpg", 850, 1150, "gold_cyber"),
        ("art_aurora_dreams.jpg", 800, 1000, "anime_sunset"),
        ("art_mech_titan.jpg", 900, 1050, "concept_landscape"),
        ("art_golden_ratio.jpg", 800, 800, "pencil_dream"),
        ("art_synthwave_highway.jpg", 850, 1000, "3d_abstract"),
    ]

    for fname, w, h, th in artworks:
        create_artwork(fname, w, h, th)

    print("All sample artworks generated successfully.")

if __name__ == '__main__':
    generate_all()

import os
from werkzeug.security import generate_password_hash
import database

def seed_database():
    database.init_db()
    conn = database.get_db_connection()
    cursor = conn.cursor()

    # Clear existing data
    cursor.execute("DELETE FROM comments")
    cursor.execute("DELETE FROM likes")
    cursor.execute("DELETE FROM saved_drawings")
    cursor.execute("DELETE FROM follows")
    cursor.execute("DELETE FROM drawings")
    cursor.execute("DELETE FROM users")
    cursor.execute("DELETE FROM categories")
    cursor.execute("DELETE FROM challenges")

    # Categories
    categories = [
        ("Digital Art", "digital-art", "🎨"),
        ("Anime & Manga", "anime-manga", "⛩️"),
        ("Concept Art", "concept-art", "🌌"),
        ("Pencil Sketches", "pencil-sketches", "✏️"),
        ("3D Render", "3d-render", "🧊"),
        ("Oil & Acrylic", "oil-acrylic", "🖌️"),
        ("Pixel Art", "pixel-art", "👾"),
        ("Cyberpunk", "cyberpunk", "⚡")
    ]
    cursor.executemany("INSERT INTO categories (name, slug, icon) VALUES (?, ?, ?)", categories)

    # Demo Users
    pwd_hash = generate_password_hash("password123")
    users = [
        ("elenav", "elena@drawhub.com", pwd_hash, "Elena Vance", "https://api.dicebear.com/7.x/avataaars/svg?seed=Elena", "Senior Concept Artist & Illustrator. Exploring cyber neon aesthetics and futuristic worlds.", 1420, 310),
        ("marcus_reed", "marcus@drawhub.com", pwd_hash, "Marcus Reed", "https://api.dicebear.com/7.x/avataaars/svg?seed=Marcus", "3D Generalist & Shader Enthusiast. Creating surreal 3D geometric abstract art.", 980, 150),
        ("sophiart", "sophia@drawhub.com", pwd_hash, "Sophia Chen", "https://api.dicebear.com/7.x/avataaars/svg?seed=Sophia", "Anime character designer & webcomic creator. Passionate about golden hour lighting.", 2350, 480),
        ("liam_sketches", "liam@drawhub.com", pwd_hash, "Liam Thorne", "https://api.dicebear.com/7.x/avataaars/svg?seed=Liam", "Traditional pencil sketch artist with a focus on dark fantasy & intricate linework.", 860, 210),
        ("mayadraws", "maya@drawhub.com", pwd_hash, "Maya Lin", "https://api.dicebear.com/7.x/avataaars/svg?seed=Maya", "Oil painter and digital portrait artist blending classical methods with modern tech.", 1750, 390)
    ]

    user_ids = []
    for u in users:
        cursor.execute("""
            INSERT INTO users (username, email, password_hash, full_name, avatar_url, bio, followers_count, following_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, u)
        user_ids.append(cursor.lastrowid)

    # Demo Drawings
    drawings = [
        (user_ids[0], "Neon Samurai: Neo-Tokyo 2099", "A futuristic cyberpunk warrior holding an energy blade against neon skyscrapers.", "Cyberpunk", "cyberpunk,digitalart,samurai,neon", "/static/images/art_neon_samurai.jpg", 3420, 482, 12),
        (user_ids[0], "Cyberpunk City Skyline", "Panoramic vista of neo-city high-rises bathed in golden laser lights.", "Digital Art", "cyberpunk,city,futuristic,architecture", "/static/images/art_cyberpunk_city.jpg", 2890, 365, 8),
        (user_ids[2], "Sunset Voyage", "Anime style illustration of a lonely traveler contemplating the golden sunset over rolling hills.", "Anime & Manga", "anime,sunset,landscape,warmth", "/static/images/art_sunset_voyage.jpg", 5120, 890, 24),
        (user_ids[3], "Celestial Gaze - Pencil Study", "Intricate dark fantasy pencil drawing of a celestial entity wrapped in golden constellations.", "Pencil Sketches", "sketch,pencil,celestial,fantasy", "/static/images/art_celestial_gaze.jpg", 1850, 290, 6),
        (user_ids[0], "Emerald Citadel", "Epic environment design of a hidden sci-fi citadel powered by ancient green crystals.", "Concept Art", "conceptart,scifi,landscape,crystal", "/static/images/art_emerald_citadel.jpg", 4210, 630, 15),
        (user_ids[1], "Quantum Sphere #09", "3D abstract raytraced geometry with metallic gold rings and fluid optics.", "3D Render", "3d,render,abstract,gold,geometry", "/static/images/art_quantum_sphere.jpg", 2300, 310, 7),
        (user_ids[4], "Velvet Portrait in Gold", "Digital oil painting featuring thick impasto brushwork with royal violet and liquid gold.", "Oil & Acrylic", "oilpainting,portrait,abstract,gold", "/static/images/art_velvet_portrait.jpg", 3100, 450, 11),
        (user_ids[2], "Cosmic Wanderer", "A starfarer gazing at a glowing golden nebula in deep space.", "Anime & Manga", "anime,space,nebula,cosmic", "/static/images/art_cosmic_wanderer.jpg", 2980, 520, 14),
        (user_ids[2], "Aurora Dreams", "Dreamy twilight scene with vibrant northern lights over snow capped peaks.", "Anime & Manga", "aurora,landscape,night,stars", "/static/images/art_aurora_dreams.jpg", 4120, 710, 19),
        (user_ids[0], "Mech Titan Vanguard", "Heavy armored mechanical construct standing guard over a ruined metropolis.", "Concept Art", "mech,robot,scifi,warrior", "/static/images/art_mech_titan.jpg", 3750, 540, 10),
        (user_ids[3], "Golden Ratio Geometry", "Detailed graphite study of natural spirals and geometric harmony.", "Pencil Sketches", "pencil,sketch,math,geometry", "/static/images/art_golden_ratio.jpg", 1420, 198, 4),
        (user_ids[1], "Synthwave Highway", "3D retro-futuristic grid road driving into a glowing low-poly sun.", "3D Render", "3d,synthwave,retro,grid,80s", "/static/images/art_synthwave_highway.jpg", 4600, 810, 22)
    ]

    drawing_ids = []
    for d in drawings:
        cursor.execute("""
            INSERT INTO drawings (user_id, title, description, category, tags, image_url, views, likes_count, comments_count)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, d)
        drawing_ids.append(cursor.lastrowid)

    # Demo Comments
    sample_comments = [
        (drawing_ids[0], user_ids[2], "The gold highlights on the katana are absolutely stunning! Beautiful lighting."),
        (drawing_ids[0], user_ids[1], "Incredible sense of depth and atmospheric perspective! Inspiring work."),
        (drawing_ids[2], user_ids[0], "This warm palette gives me so much peace. Perfect composition!"),
        (drawing_ids[2], user_ids[4], "The clouds look like watercolor magic! How long did this take?"),
        (drawing_ids[3], user_ids[2], "Pencil control on this is otherworldly! Pure masterclass."),
        (drawing_ids[5], user_ids[0], "Love the caustic reflection of gold on dark glass. Outstanding render quality!")
    ]

    for c in sample_comments:
        cursor.execute("INSERT INTO comments (drawing_id, user_id, content) VALUES (?, ?, ?)", c)

    # Demo Likes & Saved
    for i in range(len(drawing_ids)):
        cursor.execute("INSERT INTO likes (user_id, drawing_id) VALUES (?, ?)", (user_ids[0], drawing_ids[i]))
        if i % 2 == 0:
            cursor.execute("INSERT INTO saved_drawings (user_id, drawing_id) VALUES (?, ?)", (user_ids[0], drawing_ids[i]))
        if i % 3 == 0:
            cursor.execute("INSERT INTO likes (user_id, drawing_id) VALUES (?, ?)", (user_ids[1], drawing_ids[i]))

    # Demo Follows
    cursor.execute("INSERT INTO follows (follower_id, followed_id) VALUES (?, ?)", (user_ids[0], user_ids[2]))
    cursor.execute("INSERT INTO follows (follower_id, followed_id) VALUES (?, ?)", (user_ids[0], user_ids[4]))
    cursor.execute("INSERT INTO follows (follower_id, followed_id) VALUES (?, ?)", (user_ids[1], user_ids[0]))

    # Challenges
    challenges = [
        ("Gold & Cyberpunk 2026", "Create an artwork incorporating dark charcoal tones with radiant metallic gold lighting elements.", "🏆 Official Weekly", "Ends in 4 Days", 184, "$500 Wacom Voucher + Featured Banner"),
        ("Anime Sunset Glow", "Capture the magical golden hour atmosphere using warm gradients and expressive character silhouettes.", "☀️ Seasonal Challenge", "Ends in 11 Days", 312, "Pro Display Tablet + 1 Yr Premium"),
        ("Monochrome Pencil Masters", "Push your pencil textures to the limit! Pure graphite or dark ink with maximum value contrast.", "✏️ Monthly Contest", "Ends in 18 Days", 95, "ArtStation Masterclass Pass")
    ]

    for ch in challenges:
        cursor.execute("""
            INSERT INTO challenges (title, description, badge, deadline, participants_count, prize)
            VALUES (?, ?, ?, ?, ?, ?)
        """, ch)

    conn.commit()
    conn.close()
    print("Database seeded with sample users, artworks, categories, comments, and challenges.")

if __name__ == '__main__':
    seed_database()

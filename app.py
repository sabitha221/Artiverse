import os
import uuid
from flask import Flask, request, jsonify, render_template, session, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import database

app = Flask(__name__, template_folder='templates', static_folder='static')
app.secret_key = 'drawhub_secret_key_ultra_secure_2026'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB upload limit

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp', 'svg'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Helpers
def get_current_user_id():
    return session.get('user_id')

def row_to_dict(row):
    return dict(row) if row else None

# Routes
@app.route('/')
def index():
    return render_template('index.html')

# Auth Endpoints
@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    email = data.get('email', '').strip()
    password = data.get('password', '')
    full_name = data.get('full_name', '').strip() or username

    if not username or not email or not password:
        return jsonify({'error': 'Username, email and password are required'}), 400

    conn = database.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM users WHERE username = ? OR email = ?", (username, email))
    if cursor.fetchone():
        conn.close()
        return jsonify({'error': 'Username or Email already registered'}), 409

    pwd_hash = generate_password_hash(password)
    avatar_url = f"https://api.dicebear.com/7.x/avataaars/svg?seed={username}"
    bio = f"Creative artist sharing work on DrawHub!"

    cursor.execute("""
        INSERT INTO users (username, email, password_hash, full_name, avatar_url, bio)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (username, email, pwd_hash, full_name, avatar_url, bio))

    user_id = cursor.lastrowid
    conn.commit()
    conn.close()

    session['user_id'] = user_id
    session['username'] = username

    return jsonify({
        'message': 'Registration successful',
        'user': {
            'id': user_id,
            'username': username,
            'email': email,
            'full_name': full_name,
            'avatar_url': avatar_url,
            'bio': bio,
            'followers_count': 0,
            'following_count': 0
        }
    }), 201

@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    login_input = data.get('login', '').strip()
    password = data.get('password', '')

    if not login_input or not password:
        return jsonify({'error': 'Please provide email/username and password'}), 400

    conn = database.get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ? OR email = ?", (login_input, login_input))
    user = cursor.fetchone()
    conn.close()

    if not user or not check_password_hash(user['password_hash'], password):
        return jsonify({'error': 'Invalid credentials'}), 401

    session['user_id'] = user['id']
    session['username'] = user['username']

    user_dict = row_to_dict(user)
    del user_dict['password_hash']

    return jsonify({
        'message': 'Login successful',
        'user': user_dict
    })

@app.route('/api/auth/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'message': 'Logged out successfully'})

@app.route('/api/auth/me', methods=['GET'])
def get_me():
    user_id = get_current_user_id()
    if not user_id:
        return jsonify({'user': None})

    conn = database.get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, username, email, full_name, avatar_url, bio, followers_count, following_count FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()

    if not user:
        session.clear()
        return jsonify({'user': None})

    return jsonify({'user': row_to_dict(user)})

@app.route('/api/auth/forgot-password', methods=['POST'])
def forgot_password():
    data = request.get_json() or {}
    email = data.get('email', '').strip()
    if not email:
        return jsonify({'error': 'Email is required'}), 400
    
    return jsonify({'message': f'Password reset link has been sent to {email}'})

# Categories Endpoint
@app.route('/api/categories', methods=['GET'])
def get_categories():
    conn = database.get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM categories ORDER BY name ASC")
    categories = [row_to_dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({'categories': categories})

# Drawings Endpoints
@app.route('/api/drawings', methods=['GET'])
def get_drawings():
    q = request.args.get('q', '').strip()
    category = request.args.get('category', '').strip()
    sort_by = request.args.get('sort', 'trending')
    user_id_param = request.args.get('user_id')
    saved_by = request.args.get('saved_by')

    conn = database.get_db_connection()
    cursor = conn.cursor()

    query = """
        SELECT d.*, u.username as artist_username, u.full_name as artist_name, u.avatar_url as artist_avatar
        FROM drawings d
        JOIN users u ON d.user_id = u.id
    """
    conditions = []
    params = []

    if saved_by:
        query += " JOIN saved_drawings sd ON d.id = sd.drawing_id"
        conditions.append("sd.user_id = ?")
        params.append(saved_by)
    elif user_id_param:
        conditions.append("d.user_id = ?")
        params.append(user_id_param)

    if q:
        conditions.append("(d.title LIKE ? OR d.description LIKE ? OR d.tags LIKE ? OR u.username LIKE ?)")
        search_term = f"%{q}%"
        params.extend([search_term, search_term, search_term, search_term])

    if category and category != 'All':
        conditions.append("d.category = ?")
        params.append(category)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    if sort_by == 'latest':
        query += " ORDER BY d.created_at DESC"
    elif sort_by == 'top':
        query += " ORDER BY d.likes_count DESC, d.views DESC"
    else:  # trending default
        query += " ORDER BY (d.likes_count * 2 + d.views + d.comments_count * 3) DESC"

    cursor.execute(query, params)
    drawings = [row_to_dict(r) for r in cursor.fetchall()]

    # Check user liked/saved status if logged in
    current_user_id = get_current_user_id()
    if current_user_id and drawings:
        drawing_ids = [d['id'] for d in drawings]
        placeholders = ','.join('?' * len(drawing_ids))
        
        cursor.execute(f"SELECT drawing_id FROM likes WHERE user_id = ? AND drawing_id IN ({placeholders})", [current_user_id] + drawing_ids)
        liked_ids = set(r[0] for r in cursor.fetchall())

        cursor.execute(f"SELECT drawing_id FROM saved_drawings WHERE user_id = ? AND drawing_id IN ({placeholders})", [current_user_id] + drawing_ids)
        saved_ids = set(r[0] for r in cursor.fetchall())

        for d in drawings:
            d['is_liked'] = d['id'] in liked_ids
            d['is_saved'] = d['id'] in saved_ids
    else:
        for d in drawings:
            d['is_liked'] = False
            d['is_saved'] = False

    conn.close()
    return jsonify({'drawings': drawings})

@app.route('/api/drawings/<int:drawing_id>', methods=['GET'])
def get_drawing_detail(drawing_id):
    conn = database.get_db_connection()
    cursor = conn.cursor()

    # Increment view
    cursor.execute("UPDATE drawings SET views = views + 1 WHERE id = ?", (drawing_id,))
    conn.commit()

    cursor.execute("""
        SELECT d.*, u.username as artist_username, u.full_name as artist_name, u.avatar_url as artist_avatar, u.bio as artist_bio
        FROM drawings d
        JOIN users u ON d.user_id = u.id
        WHERE d.id = ?
    """, (drawing_id,))
    drawing = cursor.fetchone()

    if not drawing:
        conn.close()
        return jsonify({'error': 'Artwork not found'}), 404

    drawing_dict = row_to_dict(drawing)

    # Check user liked/saved/following status
    current_user_id = get_current_user_id()
    drawing_dict['is_liked'] = False
    drawing_dict['is_saved'] = False
    drawing_dict['is_following_artist'] = False

    if current_user_id:
        cursor.execute("SELECT 1 FROM likes WHERE user_id = ? AND drawing_id = ?", (current_user_id, drawing_id))
        drawing_dict['is_liked'] = bool(cursor.fetchone())

        cursor.execute("SELECT 1 FROM saved_drawings WHERE user_id = ? AND drawing_id = ?", (current_user_id, drawing_id))
        drawing_dict['is_saved'] = bool(cursor.fetchone())

        cursor.execute("SELECT 1 FROM follows WHERE follower_id = ? AND followed_id = ?", (current_user_id, drawing_dict['user_id']))
        drawing_dict['is_following_artist'] = bool(cursor.fetchone())

    # Fetch comments
    cursor.execute("""
        SELECT c.*, u.username, u.full_name, u.avatar_url
        FROM comments c
        JOIN users u ON c.user_id = u.id
        WHERE c.drawing_id = ?
        ORDER BY c.created_at DESC
    """, (drawing_id,))
    comments = [row_to_dict(r) for r in cursor.fetchall()]
    drawing_dict['comments'] = comments

    # Fetch related drawings by same category or artist
    cursor.execute("""
        SELECT d.id, d.title, d.image_url, d.likes_count
        FROM drawings d
        WHERE (d.category = ? OR d.user_id = ?) AND d.id != ?
        LIMIT 4
    """, (drawing_dict['category'], drawing_dict['user_id'], drawing_id))
    drawing_dict['related'] = [row_to_dict(r) for r in cursor.fetchall()]

    conn.close()
    return jsonify({'drawing': drawing_dict})

@app.route('/api/drawings', methods=['POST'])
def upload_drawing():
    user_id = get_current_user_id()
    if not user_id:
        return jsonify({'error': 'Authentication required to upload artwork'}), 401

    if 'image' not in request.files:
        return jsonify({'error': 'No image file uploaded'}), 400

    file = request.files['image']
    title = request.form.get('title', '').strip()
    description = request.form.get('description', '').strip()
    category = request.form.get('category', 'Digital Art').strip()
    tags = request.form.get('tags', '').strip()

    if not title:
        return jsonify({'error': 'Title is required'}), 400

    if file.filename == '':
        return jsonify({'error': 'No selected image file'}), 400

    if file and allowed_file(file.filename):
        ext = file.filename.rsplit('.', 1)[1].lower()
        unique_filename = f"art_{uuid.uuid4().hex[:10]}.{ext}"
        upload_path = os.path.join(app.static_folder, 'uploads', unique_filename)
        os.makedirs(os.path.dirname(upload_path), exist_ok=True)
        file.save(upload_path)
        image_url = f"/static/uploads/{unique_filename}"

        conn = database.get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO drawings (user_id, title, description, category, tags, image_url)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (user_id, title, description, category, tags, image_url))
        
        drawing_id = cursor.lastrowid
        conn.commit()
        conn.close()

        return jsonify({
            'message': 'Artwork published successfully!',
            'drawing_id': drawing_id,
            'image_url': image_url
        }), 201

    return jsonify({'error': 'Invalid file format. Allowed: PNG, JPG, JPEG, GIF, WEBP, SVG'}), 400

@app.route('/api/drawings/<int:drawing_id>/like', methods=['POST'])
def toggle_like(drawing_id):
    user_id = get_current_user_id()
    if not user_id:
        return jsonify({'error': 'Please login to like artworks'}), 401

    conn = database.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT 1 FROM likes WHERE user_id = ? AND drawing_id = ?", (user_id, drawing_id))
    exists = cursor.fetchone()

    if exists:
        cursor.execute("DELETE FROM likes WHERE user_id = ? AND drawing_id = ?", (user_id, drawing_id))
        cursor.execute("UPDATE drawings SET likes_count = MAX(0, likes_count - 1) WHERE id = ?", (drawing_id,))
        is_liked = False
    else:
        cursor.execute("INSERT INTO likes (user_id, drawing_id) VALUES (?, ?)", (user_id, drawing_id))
        cursor.execute("UPDATE drawings SET likes_count = likes_count + 1 WHERE id = ?", (drawing_id,))
        is_liked = True

    cursor.execute("SELECT likes_count FROM drawings WHERE id = ?", (drawing_id,))
    row = cursor.fetchone()
    likes_count = row['likes_count'] if row else 0

    conn.commit()
    conn.close()
    return jsonify({'is_liked': is_liked, 'likes_count': likes_count})

@app.route('/api/drawings/<int:drawing_id>/save', methods=['POST'])
def toggle_save(drawing_id):
    user_id = get_current_user_id()
    if not user_id:
        return jsonify({'error': 'Please login to save artworks'}), 401

    conn = database.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT 1 FROM saved_drawings WHERE user_id = ? AND drawing_id = ?", (user_id, drawing_id))
    exists = cursor.fetchone()

    if exists:
        cursor.execute("DELETE FROM saved_drawings WHERE user_id = ? AND drawing_id = ?", (user_id, drawing_id))
        is_saved = False
    else:
        cursor.execute("INSERT INTO saved_drawings (user_id, drawing_id) VALUES (?, ?)", (user_id, drawing_id))
        is_saved = True

    conn.commit()
    conn.close()
    return jsonify({'is_saved': is_saved})

@app.route('/api/drawings/<int:drawing_id>/comments', methods=['POST'])
def add_comment(drawing_id):
    user_id = get_current_user_id()
    if not user_id:
        return jsonify({'error': 'Please login to comment'}), 401

    data = request.get_json() or {}
    content = data.get('content', '').strip()
    if not content:
        return jsonify({'error': 'Comment content cannot be empty'}), 400

    conn = database.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("INSERT INTO comments (drawing_id, user_id, content) VALUES (?, ?, ?)", (drawing_id, user_id, content))
    comment_id = cursor.lastrowid

    cursor.execute("UPDATE drawings SET comments_count = comments_count + 1 WHERE id = ?", (drawing_id,))

    cursor.execute("""
        SELECT c.*, u.username, u.full_name, u.avatar_url
        FROM comments c
        JOIN users u ON c.user_id = u.id
        WHERE c.id = ?
    """, (comment_id,))
    new_comment = row_to_dict(cursor.fetchone())

    conn.commit()
    conn.close()

    return jsonify({'comment': new_comment}), 201

# User Profile & Follow Endpoints
@app.route('/api/users/<username>', methods=['GET'])
def get_user_profile(username):
    conn = database.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id, username, email, full_name, avatar_url, bio, followers_count, following_count, created_at FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()

    if not user:
        conn.close()
        return jsonify({'error': 'User not found'}), 404

    user_dict = row_to_dict(user)

    # Check follow status
    current_user_id = get_current_user_id()
    user_dict['is_following'] = False
    if current_user_id and current_user_id != user_dict['id']:
        cursor.execute("SELECT 1 FROM follows WHERE follower_id = ? AND followed_id = ?", (current_user_id, user_dict['id']))
        user_dict['is_following'] = bool(cursor.fetchone())

    # Get total artworks count
    cursor.execute("SELECT COUNT(*) as count FROM drawings WHERE user_id = ?", (user_dict['id'],))
    user_dict['artworks_count'] = cursor.fetchone()['count']

    conn.close()
    return jsonify({'user': user_dict})

@app.route('/api/users/<int:user_id>/follow', methods=['POST'])
def toggle_follow(user_id):
    current_user_id = get_current_user_id()
    if not current_user_id:
        return jsonify({'error': 'Please login to follow artists'}), 401

    if current_user_id == user_id:
        return jsonify({'error': 'You cannot follow yourself'}), 400

    conn = database.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT 1 FROM follows WHERE follower_id = ? AND followed_id = ?", (current_user_id, user_id))
    exists = cursor.fetchone()

    if exists:
        cursor.execute("DELETE FROM follows WHERE follower_id = ? AND followed_id = ?", (current_user_id, user_id))
        cursor.execute("UPDATE users SET followers_count = MAX(0, followers_count - 1) WHERE id = ?", (user_id,))
        cursor.execute("UPDATE users SET following_count = MAX(0, following_count - 1) WHERE id = ?", (current_user_id,))
        is_following = False
    else:
        cursor.execute("INSERT INTO follows (follower_id, followed_id) VALUES (?, ?)", (current_user_id, user_id))
        cursor.execute("UPDATE users SET followers_count = followers_count + 1 WHERE id = ?", (user_id,))
        cursor.execute("UPDATE users SET following_count = following_count + 1 WHERE id = ?", (current_user_id,))
        is_following = True

    cursor.execute("SELECT followers_count FROM users WHERE id = ?", (user_id,))
    followers_count = cursor.fetchone()['followers_count']

    conn.commit()
    conn.close()
    return jsonify({'is_following': is_following, 'followers_count': followers_count})

@app.route('/api/users/profile', methods=['PUT', 'POST'])
def update_profile():
    user_id = get_current_user_id()
    if not user_id:
        return jsonify({'error': 'Authentication required'}), 401

    conn = database.get_db_connection()
    cursor = conn.cursor()

    full_name = None
    bio = None
    avatar_url = None

    if request.is_json:
        data = request.get_json() or {}
        full_name = data.get('full_name')
        bio = data.get('bio')
        avatar_url = data.get('avatar_url')
    else:
        full_name = request.form.get('full_name')
        bio = request.form.get('bio')
        avatar_url = request.form.get('avatar_url')

    # Check avatar file upload
    if 'avatar' in request.files:
        file = request.files['avatar']
        if file and file.filename != '' and allowed_file(file.filename):
            ext = file.filename.rsplit('.', 1)[1].lower()
            unique_filename = f"avatar_{uuid.uuid4().hex[:10]}.{ext}"
            upload_path = os.path.join(app.static_folder, 'uploads', unique_filename)
            os.makedirs(os.path.dirname(upload_path), exist_ok=True)
            file.save(upload_path)
            avatar_url = f"/static/uploads/{unique_filename}"

    if full_name is not None:
        full_name = full_name.strip()
        cursor.execute("UPDATE users SET full_name = ? WHERE id = ?", (full_name, user_id))
    if bio is not None:
        bio = bio.strip()
        cursor.execute("UPDATE users SET bio = ? WHERE id = ?", (bio, user_id))
    if avatar_url is not None and avatar_url.strip() != '':
        avatar_url = avatar_url.strip()
        cursor.execute("UPDATE users SET avatar_url = ? WHERE id = ?", (avatar_url, user_id))

    conn.commit()
    cursor.execute("SELECT id, username, email, full_name, avatar_url, bio, followers_count, following_count FROM users WHERE id = ?", (user_id,))
    updated_user = row_to_dict(cursor.fetchone())
    conn.close()

    return jsonify({'user': updated_user, 'message': 'Profile updated successfully'})

# Dashboard Data Endpoint
@app.route('/api/dashboard', methods=['GET'])
def get_dashboard():
    user_id = get_current_user_id()
    if not user_id:
        return jsonify({'error': 'Please login to access dashboard'}), 401

    conn = database.get_db_connection()
    cursor = conn.cursor()

    # User profile
    cursor.execute("SELECT id, username, email, full_name, avatar_url, bio, followers_count, following_count FROM users WHERE id = ?", (user_id,))
    user = row_to_dict(cursor.fetchone())

    # User's uploaded drawings
    cursor.execute("SELECT * FROM drawings WHERE user_id = ? ORDER BY created_at DESC", (user_id,))
    my_drawings = [row_to_dict(r) for r in cursor.fetchall()]

    # User's saved drawings
    cursor.execute("""
        SELECT d.*, u.username as artist_username, u.full_name as artist_name, u.avatar_url as artist_avatar
        FROM saved_drawings sd
        JOIN drawings d ON sd.drawing_id = d.id
        JOIN users u ON d.user_id = u.id
        WHERE sd.user_id = ?
        ORDER BY sd.created_at DESC
    """, (user_id,))
    saved_drawings = [row_to_dict(r) for r in cursor.fetchall()]

    # Notifications feed (simulated recent activity)
    notifications = [
        {"id": 1, "type": "like", "text": "Marcus Reed liked your artwork 'Neon Samurai'", "time": "2 hours ago"},
        {"id": 2, "type": "comment", "text": "Sophia Chen commented: 'Beautiful lighting!'", "time": "5 hours ago"},
        {"id": 3, "type": "follow", "text": "Liam Thorne started following you", "time": "1 day ago"}
    ]

    total_views = sum(d['views'] for d in my_drawings)
    total_likes = sum(d['likes_count'] for d in my_drawings)

    stats = {
        'total_drawings': len(my_drawings),
        'total_saved': len(saved_drawings),
        'total_views': total_views,
        'total_likes': total_likes
    }

    conn.close()
    return jsonify({
        'user': user,
        'my_drawings': my_drawings,
        'saved_drawings': saved_drawings,
        'notifications': notifications,
        'stats': stats
    })

# Community Endpoints
@app.route('/api/community/leaderboard', methods=['GET'])
def get_leaderboard():
    conn = database.get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT u.id, u.username, u.full_name, u.avatar_url, u.bio, u.followers_count,
               COUNT(d.id) as artwork_count,
               COALESCE(SUM(d.likes_count), 0) as total_likes
        FROM users u
        LEFT JOIN drawings d ON u.id = d.user_id
        GROUP BY u.id
        ORDER BY (u.followers_count * 2 + SUM(d.likes_count)) DESC
        LIMIT 10
    """, ())
    leaderboard = [row_to_dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({'leaderboard': leaderboard})

@app.route('/api/community/challenges', methods=['GET'])
def get_challenges():
    conn = database.get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM challenges ORDER BY id ASC")
    challenges = [row_to_dict(r) for r in cursor.fetchall()]
    conn.close()
    return jsonify({'challenges': challenges})

@app.route('/api/community/daily-inspiration', methods=['GET'])
def get_daily_inspiration():
    conn = database.get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT d.*, u.username as artist_username, u.full_name as artist_name, u.avatar_url as artist_avatar
        FROM drawings d
        JOIN users u ON d.user_id = u.id
        ORDER BY d.likes_count DESC, d.views DESC
        LIMIT 1
    """)
    inspiration = row_to_dict(cursor.fetchone())
    conn.close()
    return jsonify({'inspiration': inspiration})

if __name__ == '__main__':
    database.init_db()
    print("Starting DrawHub server on http://127.0.0.1:5000 ...")
    app.run(host='127.0.0.1', port=5000, debug=True)

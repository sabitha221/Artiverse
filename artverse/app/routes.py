import os
import uuid
from datetime import datetime
from flask import Blueprint, request, jsonify, current_app, render_template, send_file, io
from flask_login import login_required, current_user, logout_user
from werkzeug.utils import secure_filename
from flask_bcrypt import check_password_hash, generate_password_hash
from models import db, User, Drawing, Comment, Like, SavedArtwork, NotificationSetting
from forms import EditProfileFullForm, ProfilePictureForm, ChangePasswordForm, DrawingForm

main_bp = Blueprint('main', __name__)

ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@main_bp.route('/')
def index():
    return render_template('index.html')

# --------------------------------------------------------------------------
# Settings & Profile Endpoints
# --------------------------------------------------------------------------

# 1. Edit Profile
@main_bp.route('/api/settings/profile', methods=['GET', 'PUT'])
@login_required
def manage_settings_profile():
    if request.method == 'GET':
        return jsonify({'profile': current_user.to_dict()}), 200

    data = request.get_json() if request.is_json else request.form
    username = data.get('username', '').strip()
    email = data.get('email', '').strip().lower()

    if username and username != current_user.username:
        if User.query.filter(User.username == username, User.id != current_user.id).first():
            return jsonify({'error': 'Username is already taken by another user'}), 400
        current_user.username = username

    if email and email != current_user.email:
        if User.query.filter(User.email == email, User.id != current_user.id).first():
            return jsonify({'error': 'Email is already registered by another user'}), 400
        current_user.email = email

    if 'full_name' in data: current_user.full_name = data.get('full_name', '').strip()
    if 'display_name' in data: current_user.display_name = data.get('display_name', '').strip()
    if 'bio' in data: current_user.bio = data.get('bio', '').strip()
    if 'phone' in data: current_user.phone = data.get('phone', '').strip()
    if 'website' in data: current_user.website = data.get('website', '').strip()
    if 'location' in data: current_user.location = data.get('location', '').strip()
    if 'gender' in data: current_user.gender = data.get('gender', '').strip()

    db.session.commit()
    return jsonify({
        'message': 'Profile updated successfully! ✨',
        'user': current_user.to_dict()
    }), 200

# 2. Profile Picture Upload & Removal
@main_bp.route('/api/settings/profile-picture', methods=['POST', 'DELETE'])
@login_required
def manage_profile_picture():
    if request.method == 'DELETE':
        current_user.profile_image = 'default_avatar.png'
        db.session.commit()
        return jsonify({'message': 'Profile photo removed', 'user': current_user.to_dict()}), 200

    if 'profile_image' not in request.files:
        return jsonify({'error': 'No image file uploaded'}), 400

    file = request.files['profile_image']
    if file.filename == '':
        return jsonify({'error': 'No selected image file'}), 400

    if file and allowed_file(file.filename):
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f"avatar_{current_user.id}_{uuid.uuid4().hex[:8]}.{ext}"
        
        folder = current_app.config['PROFILE_UPLOAD_FOLDER']
        os.makedirs(folder, exist_ok=True)
        file.save(os.path.join(folder, filename))

        current_user.profile_image = filename
        db.session.commit()

        return jsonify({
            'message': 'Profile picture updated successfully! 🖼️',
            'user': current_user.to_dict()
        }), 200

    return jsonify({'error': 'Invalid image format. Only PNG, JPG, and JPEG allowed.'}), 400

# 3. Security Info & 2FA Toggle
@main_bp.route('/api/settings/security', methods=['GET', 'PUT'])
@login_required
def manage_security():
    if request.method == 'GET':
        device_info = request.headers.get('User-Agent', 'Desktop Web Browser')
        return jsonify({
            'security': {
                'username': current_user.username,
                'email': current_user.email,
                'created_at': current_user.created_at.strftime('%B %d, %Y'),
                'last_login': current_user.last_login.strftime('%B %d, %Y %H:%M:%S') if current_user.last_login else 'Current Session',
                'current_device': device_info[:60],
                'two_factor_enabled': current_user.two_factor_enabled
            }
        }), 200

    data = request.get_json() or {}
    if 'two_factor_enabled' in data:
        current_user.two_factor_enabled = bool(data['two_factor_enabled'])
        db.session.commit()
        msg = 'Two-Factor Authentication Enabled 🔒' if current_user.two_factor_enabled else 'Two-Factor Authentication Disabled'
        return jsonify({'message': msg, 'two_factor_enabled': current_user.two_factor_enabled}), 200

    return jsonify({'error': 'No valid security setting provided'}), 400

# 4. Change Password
@main_bp.route('/api/settings/change-password', methods=['POST'])
@login_required
def change_password():
    data = request.get_json() if request.is_json else request.form
    current_pwd = data.get('current_password', '')
    new_pwd = data.get('new_password', '')
    confirm_pwd = data.get('confirm_password', '')

    if not current_pwd or not new_pwd or not confirm_pwd:
        return jsonify({'error': 'All password fields are required'}), 400

    if not check_password_hash(current_user.password_hash, current_pwd):
        return jsonify({'error': 'Current password is incorrect'}), 400

    if new_pwd != confirm_pwd:
        return jsonify({'error': 'New password and confirmation do not match'}), 400

    if len(new_pwd) < 6:
        return jsonify({'error': 'New password must be at least 6 characters long'}), 400

    current_user.password_hash = generate_password_hash(new_pwd).decode('utf-8')
    db.session.commit()

    return jsonify({'message': 'Password updated successfully! 🔑'}), 200

# 5. Notification Preferences
@main_bp.route('/api/settings/notifications', methods=['GET', 'PUT'])
@login_required
def manage_notifications():
    notif = NotificationSetting.query.filter_by(user_id=current_user.id).first()
    if not notif:
        notif = NotificationSetting(user_id=current_user.id)
        db.session.add(notif)
        db.session.commit()

    if request.method == 'GET':
        return jsonify({'notifications': notif.to_dict()}), 200

    data = request.get_json() or {}
    if 'email_notifs' in data: notif.email_notifs = bool(data['email_notifs'])
    if 'like_notifs' in data: notif.like_notifs = bool(data['like_notifs'])
    if 'comment_notifs' in data: notif.comment_notifs = bool(data['comment_notifs'])
    if 'follower_notifs' in data: notif.follower_notifs = bool(data['follower_notifs'])
    if 'marketing_notifs' in data: notif.marketing_notifs = bool(data['marketing_notifs'])
    if 'dark_mode_reminder' in data: notif.dark_mode_reminder = bool(data['dark_mode_reminder'])

    db.session.commit()
    return jsonify({'message': 'Notification preferences saved! 🔔', 'notifications': notif.to_dict()}), 200

# 6. Appearance Preferences
@main_bp.route('/api/settings/appearance', methods=['GET', 'PUT'])
@login_required
def manage_appearance():
    if request.method == 'GET':
        return jsonify({
            'appearance': {
                'theme_pref': current_user.theme_pref or 'dark',
                'accent_color': current_user.accent_color or '#D4AF37',
                'font_size': current_user.font_size or 'medium'
            }
        }), 200

    data = request.get_json() or {}
    if 'theme_pref' in data: current_user.theme_pref = data['theme_pref']
    if 'accent_color' in data: current_user.accent_color = data['accent_color']
    if 'font_size' in data: current_user.font_size = data['font_size']

    db.session.commit()
    return jsonify({'message': 'Appearance settings saved! 🎨', 'user': current_user.to_dict()}), 200

# 7. My Uploads Management
@main_bp.route('/api/settings/my-uploads', methods=['GET'])
@login_required
def get_my_uploads():
    drawings = Drawing.query.filter_by(user_id=current_user.id).order_by(Drawing.created_at.desc()).all()
    return jsonify({'uploads': [d.to_dict(current_user_id=current_user.id) for d in drawings]}), 200

# 8. Saved Artworks Grid
@main_bp.route('/api/user/saved-artworks', methods=['GET'])
@login_required
def get_saved_artworks():
    saved = SavedArtwork.query.filter_by(user_id=current_user.id).order_by(SavedArtwork.created_at.desc()).all()
    drawings = [s.drawing.to_dict(current_user_id=current_user.id) for s in saved if s.drawing]
    return jsonify({'saved_artworks': drawings}), 200

@main_bp.route('/drawings/<int:drawing_id>/save', methods=['POST'])
@login_required
def toggle_save_artwork(drawing_id):
    drawing = Drawing.query.get(drawing_id)
    if not drawing:
        return jsonify({'error': 'Artwork not found'}), 404

    saved = SavedArtwork.query.filter_by(drawing_id=drawing_id, user_id=current_user.id).first()
    if saved:
        db.session.delete(saved)
        is_saved = False
    else:
        new_saved = SavedArtwork(drawing_id=drawing_id, user_id=current_user.id)
        db.session.add(new_saved)
        is_saved = True

    db.session.commit()
    return jsonify({'is_saved': is_saved, 'message': 'Artwork saved to your collection' if is_saved else 'Removed from saved collection'}), 200

# 9. Account Settings & Data Export
@main_bp.route('/api/account/export-data', methods=['POST'])
@login_required
def export_user_data():
    user_data = current_user.to_dict()
    user_data['drawings'] = [d.to_dict() for d in current_user.drawings]
    user_data['likes_count'] = len(current_user.likes)
    user_data['comments_count'] = len(current_user.comments)

    return jsonify({'export': user_data, 'message': 'Account data exported successfully!'}), 200

@main_bp.route('/api/account/deactivate', methods=['POST'])
@login_required
def deactivate_account():
    logout_user()
    return jsonify({'message': 'Account deactivated. You can log back in anytime.'}), 200

@main_bp.route('/api/account/delete', methods=['DELETE'])
@login_required
def delete_account():
    user = User.query.get(current_user.id)
    logout_user()
    db.session.delete(user)
    db.session.commit()
    return jsonify({'message': 'Account deleted permanently.'}), 200

# --------------------------------------------------------------------------
# Main Drawings & Interaction Routes
# --------------------------------------------------------------------------

@main_bp.route('/profile', methods=['GET'])
def get_profile():
    username = request.args.get('username')
    if username:
        user = User.query.filter_by(username=username).first()
    elif current_user.is_authenticated:
        user = current_user
    else:
        return jsonify({'error': 'Authentication required or username parameter missing'}), 401

    if not user:
        return jsonify({'error': 'User profile not found'}), 404

    user_data = user.to_dict()
    drawings = [d.to_dict(current_user_id=current_user.id if current_user.is_authenticated else None) for d in user.drawings]
    user_data['drawings'] = drawings
    user_data['total_drawings'] = len(drawings)
    user_data['total_likes'] = sum(len(d.likes) for d in user.drawings)

    return jsonify({'profile': user_data}), 200

@main_bp.route('/drawings', methods=['GET'])
def get_drawings():
    search_query = request.args.get('search') or request.args.get('q')
    category_filter = request.args.get('category')
    own_filter = request.args.get('own')

    query = Drawing.query

    if own_filter and current_user.is_authenticated:
        query = query.filter_by(user_id=current_user.id)

    if category_filter and category_filter != 'All':
        query = query.filter_by(category=category_filter)

    if search_query:
        term = f"%{search_query.strip()}%"
        query = query.filter(Drawing.title.ilike(term) | Drawing.description.ilike(term))

    query = query.order_by(Drawing.created_at.desc())
    drawings = query.all()

    current_id = current_user.id if current_user.is_authenticated else None
    return jsonify({'drawings': [d.to_dict(current_user_id=current_id) for d in drawings]}), 200

@main_bp.route('/drawings', methods=['POST'])
@login_required
def upload_drawing():
    if 'image' not in request.files:
        return jsonify({'error': 'Artwork image file is required'}), 400

    file = request.files['image']
    title = request.form.get('title', '').strip()
    category = request.form.get('category', 'Digital Art').strip()
    description = request.form.get('description', '').strip()

    if not title:
        return jsonify({'error': 'Drawing title is required'}), 400

    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    if file and allowed_file(file.filename):
        ext = file.filename.rsplit('.', 1)[1].lower()
        filename = f"art_{current_user.id}_{uuid.uuid4().hex[:10]}.{ext}"
        
        folder = current_app.config['ARTWORK_UPLOAD_FOLDER']
        os.makedirs(folder, exist_ok=True)
        file.save(os.path.join(folder, filename))

        drawing = Drawing(
            user_id=current_user.id,
            title=title,
            category=category,
            description=description,
            image_path=filename
        )

        db.session.add(drawing)
        db.session.commit()

        return jsonify({
            'message': 'Drawing published successfully! 🎨',
            'drawing': drawing.to_dict(current_user_id=current_user.id)
        }), 201

    return jsonify({'error': 'Invalid image format. Only JPG, JPEG, and PNG allowed.'}), 400

@main_bp.route('/drawings/<int:drawing_id>', methods=['GET'])
def get_drawing_detail(drawing_id):
    drawing = Drawing.query.get(drawing_id)
    if not drawing:
        return jsonify({'error': 'Drawing not found'}), 404

    # Increment view count
    drawing.views = (drawing.views or 0) + 1
    db.session.commit()

    current_id = current_user.id if current_user.is_authenticated else None
    data = drawing.to_dict(current_user_id=current_id)
    data['comments'] = [c.to_dict() for c in drawing.comments]

    return jsonify({'drawing': data}), 200

@main_bp.route('/drawings/<int:drawing_id>', methods=['PUT'])
@login_required
def update_drawing(drawing_id):
    drawing = Drawing.query.get(drawing_id)
    if not drawing:
        return jsonify({'error': 'Drawing not found'}), 404

    if drawing.user_id != current_user.id:
        return jsonify({'error': 'Unauthorized to edit this drawing'}), 403

    data = request.get_json() if request.is_json else request.form
    title = data.get('title')
    category = data.get('category')
    description = data.get('description')

    if title: drawing.title = title.strip()
    if category: drawing.category = category.strip()
    if description is not None: drawing.description = description.strip()

    db.session.commit()
    return jsonify({
        'message': 'Drawing updated successfully! ✨',
        'drawing': drawing.to_dict(current_user_id=current_user.id)
    }), 200

@main_bp.route('/drawings/<int:drawing_id>', methods=['DELETE'])
@login_required
def delete_drawing(drawing_id):
    drawing = Drawing.query.get(drawing_id)
    if not drawing:
        return jsonify({'error': 'Drawing not found'}), 404

    if drawing.user_id != current_user.id:
        return jsonify({'error': 'Unauthorized to delete this drawing'}), 403

    try:
        file_path = os.path.join(current_app.config['ARTWORK_UPLOAD_FOLDER'], drawing.image_path)
        if os.path.exists(file_path):
            os.remove(file_path)
    except Exception:
        pass

    db.session.delete(drawing)
    db.session.commit()

    return jsonify({'message': 'Drawing deleted successfully'}), 200

@main_bp.route('/drawings/<int:drawing_id>/like', methods=['POST'])
@login_required
def toggle_like(drawing_id):
    drawing = Drawing.query.get(drawing_id)
    if not drawing:
        return jsonify({'error': 'Drawing not found'}), 404

    like = Like.query.filter_by(drawing_id=drawing_id, user_id=current_user.id).first()

    if like:
        db.session.delete(like)
        is_liked = False
    else:
        new_like = Like(drawing_id=drawing_id, user_id=current_user.id)
        db.session.add(new_like)
        is_liked = True

    db.session.commit()
    return jsonify({
        'is_liked': is_liked,
        'likes_count': len(drawing.likes)
    }), 200

@main_bp.route('/drawings/<int:drawing_id>/comment', methods=['POST'])
@login_required
def add_comment(drawing_id):
    drawing = Drawing.query.get(drawing_id)
    if not drawing:
        return jsonify({'error': 'Drawing not found'}), 404

    data = request.get_json() if request.is_json else request.form
    comment_text = data.get('comment', '').strip()

    if not comment_text:
        return jsonify({'error': 'Comment content cannot be empty'}), 400

    comment = Comment(
        drawing_id=drawing_id,
        user_id=current_user.id,
        comment=comment_text
    )

    db.session.add(comment)
    db.session.commit()

    return jsonify({
        'message': 'Comment added successfully',
        'comment': comment.to_dict()
    }), 201

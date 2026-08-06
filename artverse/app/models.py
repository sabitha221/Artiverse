from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()

class User(db.Model, UserMixin):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    
    # Extended Profile Details
    full_name = db.Column(db.String(120), nullable=True)
    display_name = db.Column(db.String(120), nullable=True)
    profile_image = db.Column(db.String(255), default='default_avatar.png')
    bio = db.Column(db.Text, nullable=True)
    phone = db.Column(db.String(30), nullable=True)
    website = db.Column(db.String(255), nullable=True)
    location = db.Column(db.String(120), nullable=True)
    gender = db.Column(db.String(30), nullable=True)
    
    # Security & Preferences
    two_factor_enabled = db.Column(db.Boolean, default=False)
    theme_pref = db.Column(db.String(20), default='dark')
    accent_color = db.Column(db.String(20), default='#D4AF37')
    font_size = db.Column(db.String(20), default='medium')
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    drawings = db.relationship('Drawing', backref='author', lazy=True, cascade='all, delete-orphan')
    comments = db.relationship('Comment', backref='user', lazy=True, cascade='all, delete-orphan')
    likes = db.relationship('Like', backref='user', lazy=True, cascade='all, delete-orphan')
    saved_artworks = db.relationship('SavedArtwork', backref='user', lazy=True, cascade='all, delete-orphan')
    notification_settings = db.relationship('NotificationSetting', backref='user', uselist=False, cascade='all, delete-orphan')

    def to_dict(self):
        avatar = self.profile_image
        if avatar and not (avatar.startswith('http') or avatar.startswith('/static/')):
            avatar = f"/static/uploads/profile/{avatar}"
        elif not avatar:
            avatar = f"https://api.dicebear.com/7.x/avataaars/svg?seed={self.username}"

        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'full_name': self.full_name or self.username,
            'display_name': self.display_name or self.full_name or self.username,
            'profile_image': avatar,
            'bio': self.bio or '',
            'phone': self.phone or '',
            'website': self.website or '',
            'location': self.location or '',
            'gender': self.gender or '',
            'two_factor_enabled': self.two_factor_enabled,
            'theme_pref': self.theme_pref,
            'accent_color': self.accent_color,
            'font_size': self.font_size,
            'created_at': self.created_at.strftime('%B %d, %Y'),
            'last_login': self.last_login.strftime('%Y-%m-%d %H:%M:%S') if self.last_login else 'Just now'
        }

class Drawing(db.Model):
    __tablename__ = 'artworks'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, nullable=True)
    image_path = db.Column(db.String(255), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    views = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    comments = db.relationship('Comment', backref='drawing', lazy=True, cascade='all, delete-orphan')
    likes = db.relationship('Like', backref='drawing', lazy=True, cascade='all, delete-orphan')
    saved_instances = db.relationship('SavedArtwork', backref='drawing', lazy=True, cascade='all, delete-orphan')

    def to_dict(self, current_user_id=None):
        liked = False
        saved = False
        if current_user_id:
            liked = Like.query.filter_by(drawing_id=self.id, user_id=current_user_id).first() is not None
            saved = SavedArtwork.query.filter_by(drawing_id=self.id, user_id=current_user_id).first() is not None

        img_url = self.image_path
        if img_url and not (img_url.startswith('http') or img_url.startswith('/static/')):
            img_url = f"/static/uploads/artworks/{img_url}"

        return {
            'id': self.id,
            'user_id': self.user_id,
            'title': self.title,
            'description': self.description or '',
            'image_path': self.image_path,
            'image_url': img_url,
            'category': self.category,
            'views': self.views,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'artist_username': self.author.username if self.author else 'Unknown',
            'artist_avatar': self.author.to_dict()['profile_image'] if self.author else '',
            'likes_count': len(self.likes),
            'comments_count': len(self.comments),
            'is_liked': liked,
            'is_saved': saved
        }

class Comment(db.Model):
    __tablename__ = 'comments'

    id = db.Column(db.Integer, primary_key=True)
    drawing_id = db.Column(db.Integer, db.ForeignKey('artworks.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    comment = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'drawing_id': self.drawing_id,
            'user_id': self.user_id,
            'comment': self.comment,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            'username': self.user.username if self.user else 'Unknown',
            'avatar_url': self.user.to_dict()['profile_image'] if self.user else ''
        }

class Like(db.Model):
    __tablename__ = 'likes'

    id = db.Column(db.Integer, primary_key=True)
    drawing_id = db.Column(db.Integer, db.ForeignKey('artworks.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    __table_args__ = (db.UniqueConstraint('drawing_id', 'user_id', name='unique_user_artwork_like'),)

class SavedArtwork(db.Model):
    __tablename__ = 'saved_artworks'

    id = db.Column(db.Integer, primary_key=True)
    drawing_id = db.Column(db.Integer, db.ForeignKey('artworks.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint('drawing_id', 'user_id', name='unique_user_artwork_saved'),)

class NotificationSetting(db.Model):
    __tablename__ = 'notification_settings'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    email_notifs = db.Column(db.Boolean, default=True)
    like_notifs = db.Column(db.Boolean, default=True)
    comment_notifs = db.Column(db.Boolean, default=True)
    follower_notifs = db.Column(db.Boolean, default=True)
    marketing_notifs = db.Column(db.Boolean, default=False)
    dark_mode_reminder = db.Column(db.Boolean, default=True)

    def to_dict(self):
        return {
            'email_notifs': self.email_notifs,
            'like_notifs': self.like_notifs,
            'comment_notifs': self.comment_notifs,
            'follower_notifs': self.follower_notifs,
            'marketing_notifs': self.marketing_notifs,
            'dark_mode_reminder': self.dark_mode_reminder
        }

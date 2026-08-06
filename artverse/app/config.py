import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'drawhub_super_secret_key_2026_x79a'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or f"sqlite:///{os.path.join(BASE_DIR, 'drawhub.db')}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Upload Directories
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')
    PROFILE_UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads', 'profile')
    ARTWORK_UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads', 'artworks')

    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max upload
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}

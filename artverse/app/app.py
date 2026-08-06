import os
from flask import Flask
from flask_bcrypt import Bcrypt
from flask_login import LoginManager
from config import Config
from models import db, User, Drawing, Comment, Like

bcrypt = Bcrypt()
login_manager = LoginManager()

def create_app(config_class=Config):
    app = Flask(__name__, static_folder='static', template_folder='templates')
    app.config.from_object(config_class)

    # Initialize extensions
    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)

    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register blueprints
    from auth import auth_bp
    from routes import main_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)

    # Ensure uploads folder exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # Initialize Database & Seed Users
    with app.app_context():
        db.create_all()

        # Seed Development User: Sabitha / r15 lover
        seed_email = "sabitha@example.com"
        seed_user = User.query.filter_by(email=seed_email).first()

        if not seed_user:
            hashed_pwd = bcrypt.generate_password_hash("r15 lover").decode('utf-8')
            seed_user = User(
                username="Sabitha",
                email=seed_email,
                password_hash=hashed_pwd,
                profile_image="https://api.dicebear.com/7.x/avataaars/svg?seed=Sabitha",
                bio="Digital illustrator & concept artist. Passionate about motorbikes and vibrant neon art."
            )
            db.session.add(seed_user)
            db.session.commit()
            print("Development Seed User created: Sabitha (sabitha@example.com / r15 lover)")

        # Seed sample drawings if database is empty
        if Drawing.query.count() == 0:
            sample_drawings = [
                Drawing(
                    user_id=seed_user.id,
                    title="Neon R15 Superbike Study",
                    category="Digital Art",
                    description="Futuristic neon glow artwork depicting a customized Yamaha R15 in cyber Tokyo.",
                    image_path="/static/images/art_neon_samurai.jpg"
                ),
                Drawing(
                    user_id=seed_user.id,
                    title="Cyberpunk Skyline 2099",
                    category="Cyberpunk",
                    description="Panoramic vista of neo-city high-rises bathed in golden laser lights.",
                    image_path="/static/images/art_cyberpunk_city.jpg"
                ),
                Drawing(
                    user_id=seed_user.id,
                    title="Golden Hour Sunset",
                    category="Anime & Manga",
                    description="Anime style illustration of a traveler contemplating the golden sunset.",
                    image_path="/static/images/art_sunset_voyage.jpg"
                )
            ]
            db.session.add_all(sample_drawings)
            db.session.commit()
            print("Sample drawings seeded into database.")

    return app

if __name__ == '__main__':
    app = create_app()
    print("Starting DrawHub Flask server on http://127.0.0.1:5000 ...")
    app.run(host='127.0.0.1', port=5000, debug=True)

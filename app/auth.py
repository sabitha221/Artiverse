from flask import Blueprint, request, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from flask_bcrypt import generate_password_hash, check_password_hash
from models import db, User
from forms import RegistrationForm, LoginForm

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user using Flask-WTF validation and Bcrypt password hashing."""
    data = request.get_json() if request.is_json else request.form
    form = RegistrationForm(data=data, csrf_enabled=False)

    if form.validate():
        username = form.username.data.strip()
        email = form.email.data.strip().lower()
        password = form.password.data

        hashed_pwd = generate_password_hash(password).decode('utf-8')
        user = User(
            username=username,
            email=email,
            password_hash=hashed_pwd,
            profile_image=f"https://api.dicebear.com/7.x/avataaars/svg?seed={username}",
            bio="Creative artist sharing work on DrawHub!"
        )

        db.session.add(user)
        db.session.commit()

        login_user(user, remember=True)

        return jsonify({
            'message': 'Registration successful',
            'user': user.to_dict()
        }), 201

    # Validation errors
    errors = {field: errs[0] for field, errs in form.errors.items()}
    return jsonify({'error': 'Validation failed', 'details': errors}), 400

@auth_bp.route('/login', methods=['POST'])
def login():
    """Authenticate user credentials using Flask-Bcrypt and manage session with Flask-Login."""
    data = request.get_json() if request.is_json else request.form
    login_input = data.get('login', '').strip()
    password = data.get('password', '')
    remember = data.get('remember', False)

    if not login_input or not password:
        return jsonify({'error': 'Please provide both username/email and password'}), 400

    user = User.query.filter((User.username == login_input) | (User.email == login_input.lower())).first()

    if user and check_password_hash(user.password_hash, password):
        login_user(user, remember=remember)
        return jsonify({
            'message': 'Login successful',
            'user': user.to_dict()
        }), 200

    return jsonify({'error': 'Invalid username/email or password'}), 401

@auth_bp.route('/logout', methods=['GET', 'POST'])
def logout():
    """Logout current authenticated user session."""
    if current_user.is_authenticated:
        logout_user()
    return jsonify({'message': 'Logged out successfully'}), 200

@auth_bp.route('/api/auth/me', methods=['GET'])
def get_me():
    """Get current logged-in user profile details."""
    if current_user.is_authenticated:
        return jsonify({'user': current_user.to_dict()}), 200
    return jsonify({'user': None}), 200

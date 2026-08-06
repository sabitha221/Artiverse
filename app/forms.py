from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed, FileRequired
from wtforms import StringField, PasswordField, TextAreaField, SelectField, BooleanField
from wtforms.validators import DataRequired, Email, Length, EqualTo, ValidationError, Optional, URL
from models import User

class RegistrationForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=80)])
    email = StringField('Email', validators=[DataRequired(), Email(), Length(max=120)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=4)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])

    def validate_username(self, username):
        user = User.query.filter_by(username=username.data.strip()).first()
        if user:
            raise ValidationError('Username is already taken.')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data.strip().lower()).first()
        if user:
            raise ValidationError('Email is already registered.')

class LoginForm(FlaskForm):
    login = StringField('Email or Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember = BooleanField('Remember Me')

class EditProfileFullForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=80)])
    full_name = StringField('Full Name', validators=[Optional(), Length(max=120)])
    display_name = StringField('Display Name', validators=[Optional(), Length(max=120)])
    bio = TextAreaField('Bio', validators=[Optional(), Length(max=500)])
    email = StringField('Email', validators=[DataRequired(), Email(), Length(max=120)])
    phone = StringField('Phone Number', validators=[Optional(), Length(max=30)])
    website = StringField('Website', validators=[Optional(), Length(max=255)])
    location = StringField('Location', validators=[Optional(), Length(max=120)])
    gender = SelectField('Gender', choices=[('', 'Prefer not to say'), ('Male', 'Male'), ('Female', 'Female'), ('Non-binary', 'Non-binary'), ('Custom', 'Custom')], validators=[Optional()])

class ProfilePictureForm(FlaskForm):
    profile_image = FileField('Profile Photo', validators=[
        FileRequired('Image file is required'),
        FileAllowed(['jpg', 'jpeg', 'png'], 'Only JPG, JPEG, and PNG images allowed!')
    ])

class ChangePasswordForm(FlaskForm):
    current_password = PasswordField('Current Password', validators=[DataRequired()])
    new_password = PasswordField('New Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('new_password', message='Passwords must match')])

class DrawingForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(max=120)])
    category = SelectField('Category', choices=[
        ('Digital Art', 'Digital Art'),
        ('Anime & Manga', 'Anime & Manga'),
        ('Concept Art', 'Concept Art'),
        ('Pencil Sketches', 'Pencil Sketches'),
        ('3D Render', '3D Render'),
        ('Oil & Acrylic', 'Oil & Acrylic'),
        ('Cyberpunk', 'Cyberpunk')
    ], validators=[DataRequired()])
    description = TextAreaField('Description')
    image = FileField('Drawing Image', validators=[
        FileRequired('An artwork image file is required!'),
        FileAllowed(['jpg', 'jpeg', 'png'], 'Only JPG, JPEG, and PNG images allowed!')
    ])

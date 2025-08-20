from flask import Flask, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, current_user, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os

# ---------------- App Setup ----------------
app = Flask(__name__)
app.config['SECRET_KEY'] = "course123"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///student.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"

# ---------------- Models ----------------
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    enrollments = db.relationship('Enrollment', backref='user', lazy=True)

class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=True)
    enrollments = db.relationship('Enrollment', backref='course', lazy=True)

class Enrollment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)

# ---------------- Login Loader ----------------
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---------------- Initialize DB ----------------
with app.app_context():
    db.create_all()
    if not Course.query.first():
        courses = [
            Course(name="Python Basics", description="Learn Python from scratch."),
            Course(name="Web Development", description="HTML, CSS, JS, Flask."),
            Course(name="Data Science", description="Pandas, NumPy, ML basics.")
        ]
        db.session.bulk_save_objects(courses)
        db.session.commit()

# ---------------- Routes ----------------
@app.route('/')
def home():
    return redirect(url_for('login'))

# ----- Register -----
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form['email'].strip()
        password = request.form['password'].strip()

        if not email or not password:
            flash("Email and password are required.", "danger")
            return redirect(url_for('register'))

        if len(password) < 8:
            flash("Password must be at least 8 characters.", "danger")
            return redirect(url_for('register'))

        if User.query.filter_by(email=email).first():
            flash("Email already registered!", "danger")
            return redirect(url_for('register'))

        hashed_pw = generate_password_hash(password)
        user = User(email=email, password=hashed_pw)
        db.session.add(user)
        db.session.commit()

        flash("Registered successfully! Please login.", "success")
        return redirect(url_for('login'))
    return render_template('register.html')

# ----- Login -----
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip()
        password = request.form['password'].strip()
        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            flash("Login successful!", "success")
            return redirect(url_for('courses'))
        flash("Invalid credentials", "danger")
    return render_template('login.html')

# ----- Logout -----
@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Logged out.", "info")
    return redirect(url_for('login'))

# ----- Courses -----
@app.route('/courses')
@login_required
def courses():
    all_courses = Course.query.all()
    enrolled_courses = [e.course_id for e in current_user.enrollments]
    return render_template('courses.html', courses=all_courses, enrolled=enrolled_courses)

@app.route('/enroll/<int:course_id>')
@login_required
def enroll(course_id):
    if Enrollment.query.filter_by(user_id=current_user.id, course_id=course_id).first():
        flash("Already enrolled in this course.", "info")
    else:
        enrollment = Enrollment(user_id=current_user.id, course_id=course_id, date=datetime.utcnow())
        db.session.add(enrollment)
        db.session.commit()
        flash("Enrollment successful!", "success")
    return redirect(url_for('courses'))

@app.route('/my_enrollments')
@login_required
def my_enrollments():
    enrollments = Enrollment.query.filter_by(user_id=current_user.id).all()
    return render_template('enrollments.html', enrollments=enrollments)

# ---------------- Run App ----------------
if __name__ == "__main__":
    app.run(debug=False)

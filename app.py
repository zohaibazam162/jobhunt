from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime, timedelta
import os
from functools import wraps

app = Flask(__name__)
app.secret_key = "supersecretkey"

# SQLite database setup
basedir = os.path.abspath(os.path.dirname(__file__))
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(basedir, "jobhunt.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# image upload config
UPLOAD_FOLDER = os.path.join(basedir, "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # 2MB

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

db = SQLAlchemy(app)

# ===================== HELPERS =====================

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper

def role_required(role_name):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if "user_id" not in session or session.get("role") != role_name:
                flash("You are not allowed to access this page.", "warning")
                return redirect(url_for("login"))
            return f(*args, **kwargs)
        return wrapper
    return decorator

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ===================== DATABASE MODELS =====================

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # seeker or employer
    pw_hash = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    company = db.relationship("Company", backref="owner", uselist=False)
    applications = db.relationship("Application", backref="user", lazy=True)


class Company(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    owner_user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    jobs = db.relationship("Job", backref="company", lazy=True)


class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey("company.id"))
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text, nullable=False)

    category = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(50), nullable=False)
    location = db.Column(db.String(100), nullable=False)
    experience = db.Column(db.String(50), nullable=False)

    salary_min = db.Column(db.Integer)
    salary_max = db.Column(db.Integer)

    deadline = db.Column(db.Date)
    # Open / Closed
    status = db.Column(db.String(20), default="Open") 
    # comma-separated list
    skills = db.Column(db.String(255))  

    # image filename
    image = db.Column(db.String(255))

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    applications = db.relationship("Application", backref="job", lazy=True)

    @property
    def company_name(self):
        return self.company.name if self.company else "Unknown"


class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey("job.id"))
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    # Pending/Accepted/Rejected
    status = db.Column(db.String(50), default="Pending")  
    cover_note = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# ===================== ROUTES =====================

@app.route("/")
def home():
    featured_jobs = Job.query.order_by(Job.created_at.desc()).limit(3).all()
    return render_template("home.html", featured_jobs=featured_jobs)

# ---------- Register ----------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "seeker")

        if not name or not email or not phone or not password:
            flash("Please fill in all required fields.", "danger")
            return redirect(url_for("register"))

        if User.query.filter_by(email=email).first():
            flash("Email already registered!", "danger")
            return redirect(url_for("register"))

        pw_hash = generate_password_hash(password)
        new_user = User(name=name, email=email, phone=phone, pw_hash=pw_hash, role=role)
        db.session.add(new_user)
        db.session.commit()

        if role == "employer":
            company_name = request.form.get("company_name", "").strip()
            company_description = request.form.get("company_description", "").strip()

            if not company_name:
                flash("Company name is required for employers.", "danger")
                return redirect(url_for("register"))

            company = Company(
                name=company_name,
                description=company_description,
                owner=new_user
            )
            db.session.add(company)
            db.session.commit()

        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")

# ---------- Login ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.pw_hash, password):
            session["user_id"] = user.id
            session["role"] = user.role
            session["name"] = user.name
            flash("Login successful!", "success")
            return redirect(url_for("dashboard"))

        flash("Invalid credentials.", "danger")
        return redirect(url_for("login"))

    return render_template("login.html")

# ---------- Logout ----------
@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for("home"))

# ---------- Add Job ----------
@app.route("/add_job", methods=["GET", "POST"])
@role_required("employer")
def add_job():
    user = User.query.get(session["user_id"])
    if not user.company:
        flash("You must create a company profile before posting jobs.", "warning")
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        category = request.form.get("category", "").strip()
        jtype = request.form.get("type", "").strip()
        location = request.form.get("location", "").strip()
        experience = request.form.get("experience", "").strip()
        skills = request.form.get("skills", "").strip()

        salary_min = request.form.get("salary_min") or None
        salary_max = request.form.get("salary_max") or None
        deadline_raw = request.form.get("deadline") or None

        if not title or not description or not category or not jtype or not location or not experience or not skills:
            flash("Please fill in all required job fields.", "danger")
            return redirect(url_for("add_job"))

        deadline = None
        if deadline_raw:
            try:
                deadline = datetime.strptime(deadline_raw, "%Y-%m-%d").date()
            except ValueError:
                flash("Invalid deadline date format.", "danger")
                return redirect(url_for("add_job"))

        image_file = request.files.get("image")
        image_filename = None
        if image_file and image_file.filename:
            if allowed_file(image_file.filename):
                safe_name = secure_filename(image_file.filename)
                name_part, ext_part = os.path.splitext(safe_name)
                stamped = f"{name_part}_{int(datetime.utcnow().timestamp())}{ext_part}"
                image_path = os.path.join(app.config["UPLOAD_FOLDER"], stamped)
                image_file.save(image_path)
                image_filename = stamped
            else:
                flash("Invalid image type. Use png, jpg, jpeg, gif, or webp.", "danger")
                return redirect(url_for("add_job"))

        new_job = Job(
            company=user.company,
            title=title,
            description=description,
            category=category,
            type=jtype,
            location=location,
            experience=experience,
            skills=skills,
            salary_min=int(salary_min) if salary_min else None,
            salary_max=int(salary_max) if salary_max else None,
            deadline=deadline,
            status="Open",
            image=image_filename
        )
        db.session.add(new_job)
        db.session.commit()

        flash("Job posted successfully!", "success")
        return redirect(url_for("dashboard"))

    return render_template("add_job.html")

# ---------- Jobs List ----------
@app.route("/jobs")
def jobs():
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    jtype = request.args.get("type", "").strip()
    location = request.args.get("location", "").strip()
    experience = request.args.get("experience", "").strip()
    salary_min = request.args.get("salary_min", "").strip()
    salary_max = request.args.get("salary_max", "").strip()
    sort = request.args.get("sort", "").strip()

    query = Job.query.filter(Job.status == "Open")

    if q:
        like = f"%{q}%"
        query = query.filter(
            db.or_(
                Job.title.ilike(like),
                Job.description.ilike(like),
                Job.skills.ilike(like)
            )
        )
    if category:
        query = query.filter(Job.category.ilike(f"%{category}%"))
    if jtype:
        query = query.filter(Job.type.ilike(f"%{jtype}%"))
    if location:
        query = query.filter(Job.location.ilike(f"%{location}%"))
    if experience:
        query = query.filter(Job.experience.ilike(f"%{experience}%"))

    if salary_min.isdigit():
        query = query.filter(Job.salary_min >= int(salary_min))
    if salary_max.isdigit():
        query = query.filter(Job.salary_max <= int(salary_max))

    if sort == "newest":
        query = query.order_by(Job.created_at.desc())
    elif sort == "deadline":
        query = query.order_by(Job.deadline.asc().nullslast())
    elif sort == "salary_high":
        query = query.order_by(Job.salary_max.desc().nullslast())
    elif sort == "salary_low":
        query = query.order_by(Job.salary_min.asc().nullslast())
    else:
        query = query.order_by(Job.created_at.desc())

    jobs = query.all()
    return render_template("jobs.html", jobs=jobs)

# ---------- Job Detail ----------
@app.route("/jobs/<int:job_id>")
def job_detail(job_id):
    job = Job.query.get_or_404(job_id)

    applied = False
    if session.get("user_id") and session.get("role") == "seeker":
        applied = Application.query.filter_by(
            user_id=session["user_id"],
            job_id=job_id
        ).first() is not None

    return render_template("job_detail.html", job=job, applied=applied)

# ---------- Apply for Job ----------
@app.route("/apply/<int:job_id>", methods=["POST"])
@role_required("seeker")
def apply_job(job_id):
    existing = Application.query.filter_by(
        user_id=session["user_id"],
        job_id=job_id
    ).first()

    if existing:
        flash("You already applied for this job.", "info")
        return redirect(url_for("job_detail", job_id=job_id))

    new_app = Application(job_id=job_id, user_id=session["user_id"], status="Pending")
    db.session.add(new_app)
    db.session.commit()

    flash("Application submitted!", "success")
    return redirect(url_for("job_detail", job_id=job_id))

# ---------- Dashboard ----------
@app.route("/dashboard")
@login_required
def dashboard():
    user = User.query.get(session["user_id"])

    if user.role == "employer":
        company = user.company
        employer_jobs = Job.query.filter_by(company_id=company.id).all() if company else []

        total_jobs = len(employer_jobs)
        open_jobs = len([j for j in employer_jobs if j.status == "Open"])
        closed_jobs = len([j for j in employer_jobs if j.status == "Closed"])

        job_ids = [j.id for j in employer_jobs]
        apps_query = Application.query.filter(Application.job_id.in_(job_ids)) if job_ids else None

        total_applications = apps_query.count() if apps_query else 0
        pending_apps = apps_query.filter_by(status="Pending").count() if apps_query else 0
        accepted_apps = apps_query.filter_by(status="Accepted").count() if apps_query else 0
        rejected_apps = apps_query.filter_by(status="Rejected").count() if apps_query else 0

        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        recent_jobs = Job.query.filter(
            Job.company_id == company.id,
            Job.created_at >= seven_days_ago
        ).count() if company else 0

        for j in employer_jobs:
            j.app_count = Application.query.filter_by(job_id=j.id).count()

        return render_template(
            "dashboard.html",
            user=user,
            jobs=employer_jobs,
            total_jobs=total_jobs,
            open_jobs=open_jobs,
            closed_jobs=closed_jobs,
            total_applications=total_applications,
            pending_apps=pending_apps,
            accepted_apps=accepted_apps,
            rejected_apps=rejected_apps,
            recent_jobs=recent_jobs
        )

    applications = Application.query.filter_by(user_id=user.id).all()
    total_apps = len(applications)
    pending_apps = len([a for a in applications if a.status == "Pending"])
    accepted_apps = len([a for a in applications if a.status == "Accepted"])
    rejected_apps = len([a for a in applications if a.status == "Rejected"])

    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    weekly_apps = Application.query.filter(
        Application.user_id == user.id,
        Application.created_at >= seven_days_ago
    ).count()

    viewed_jobs = 0

    return render_template(
        "dashboard.html",
        user=user,
        applications=applications,
        total_apps=total_apps,
        pending_apps=pending_apps,
        accepted_apps=accepted_apps,
        rejected_apps=rejected_apps,
        weekly_apps=weekly_apps,
        viewed_jobs=viewed_jobs
    )

# ---------- Account ----------
@app.route("/account", methods=["GET", "POST"])
@login_required
def account():
    user = User.query.get(session["user_id"])

    if request.method == "POST":
        user.name = request.form.get("name", user.name).strip()
        user.phone = request.form.get("phone", user.phone).strip()
        db.session.commit()
        session["name"] = user.name
        flash("Profile updated successfully.", "success")
        return redirect(url_for("account"))

    return render_template("account.html", user=user)

# ---------- Initialise DB ----------
@app.cli.command("initdb")
def initdb():
    db.create_all()
    print("Database initialized.")

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)

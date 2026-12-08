import os
import sqlite3
from datetime import datetime
from functools import wraps
from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session, jsonify
)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-prod")

INSTANCE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "instance")
os.makedirs(INSTANCE_DIR, exist_ok=True)
DB_NAME = os.environ.get("DB_PATH", os.path.join(INSTANCE_DIR, "jobs.db"))


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('candidate', 'recruiter')),
            created_at TEXT NOT NULL
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recruiter_id INTEGER,
            title TEXT NOT NULL,
            company TEXT NOT NULL,
            location TEXT NOT NULL,
            job_type TEXT NOT NULL,
            category TEXT NOT NULL,
            salary TEXT NOT NULL,
            skills TEXT NOT NULL,
            description TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (recruiter_id) REFERENCES users (id)
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER NOT NULL,
            user_id INTEGER,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT NOT NULL,
            portfolio_url TEXT,
            cover_note TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Pending',
            applied_at TEXT NOT NULL,
            FOREIGN KEY (job_id) REFERENCES jobs (id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    """)

    # Seed demo users if empty
    user_count = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if user_count == 0:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        c.execute(
            "INSERT INTO users (name, email, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
            ("Ananya Sharma (Recruiter)", "recruiter@demo.com", generate_password_hash("demo123"), "recruiter", now),
        )
        c.execute(
            "INSERT INTO users (name, email, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
            ("Rohan Mehta (Candidate)", "candidate@demo.com", generate_password_hash("demo123"), "candidate", now),
        )
        conn.commit()

    # Seed realistic jobs if empty
    job_count = c.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    if job_count == 0:
        recruiter = c.execute("SELECT id FROM users WHERE role = 'recruiter' LIMIT 1").fetchone()
        recruiter_id = recruiter["id"] if recruiter else 1
        today = datetime.now().strftime("%b %d, %Y")
        sample_jobs = [
            (
                recruiter_id, "Junior DevOps Engineer", "CloudScale Technologies", "Mumbai, India (Hybrid)",
                "Full-Time", "DevOps & Cloud", "₹6 – 10 LPA", "Docker, GitHub Actions, AWS, Linux",
                "Join our cloud infrastructure team to build and maintain automated CI/CD pipelines, containerized microservices, and monitoring dashboards using Prometheus and Grafana. Ideal for fresh graduates or final-year students with hands-on Docker and Linux skills.",
                today
            ),
            (
                recruiter_id, "Backend Python Developer", "FinEdge Solutions", "Bengaluru, India",
                "Full-Time", "Engineering", "₹8 – 14 LPA", "Python, Flask, PostgreSQL, REST APIs",
                "We are looking for a Backend Developer to design scalable REST APIs, manage relational databases, and collaborate with frontend engineers. You will write clean, tested Python code and deploy services in Docker containers.",
                today
            ),
            (
                recruiter_id, "Frontend Web Developer Intern", "PixelCraft Studio", "Remote",
                "Internship", "Engineering", "₹20,000 / month", "HTML5, CSS3, JavaScript, Responsive UI",
                "Work alongside our product designers to craft fast, accessible, mobile-first interfaces. Great opportunity to ship real production features and learn modern Git workflows.",
                today
            ),
            (
                recruiter_id, "Cloud & Site Reliability Intern", "NexaCloud Systems", "Pune, India",
                "Internship", "DevOps & Cloud", "₹25,000 / month", "AWS EC2, Nginx, Bash, Monitoring",
                "Assist our SRE team in automating cloud deployments, writing health checks, configuring reverse proxies, and improving uptime observability across staging environments.",
                today
            ),
            (
                recruiter_id, "Data Analyst", "InsightMetrics Labs", "Mumbai, India",
                "Full-Time", "Data & AI", "₹7 – 11 LPA", "SQL, Python, Excel, Power BI",
                "Turn raw business datasets into clear dashboards and actionable insights. You will work directly with product and finance stakeholders to track KPIs and forecast trends.",
                today
            ),
            (
                recruiter_id, "UI/UX Product Designer", "Verve Digital", "Remote",
                "Contract", "Design", "₹50,000 – ₹75,000 / month", "Figma, Wireframing, Design Systems",
                "Design intuitive user journeys and clean component libraries for our B2B SaaS platform. Portfolio showcasing web application designs required.",
                today
            ),
        ]
        c.executemany(
            """INSERT INTO jobs
               (recruiter_id, title, company, location, job_type, category, salary, skills, description, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            sample_jobs,
        )
        conn.commit()

    conn.close()


init_db()


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("login", next=request.path))
        return f(*args, **kwargs)
    return decorated


def recruiter_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in as a recruiter to continue.", "warning")
            return redirect(url_for("login", next=request.path))
        if session.get("user_role") != "recruiter":
            flash("This page is only accessible to Recruiter accounts.", "error")
            return redirect(url_for("home"))
        return f(*args, **kwargs)
    return decorated


@app.route("/")
def home():
    conn = get_db()
    featured_jobs = conn.execute("SELECT * FROM jobs ORDER BY id DESC LIMIT 6").fetchall()
    total_jobs = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
    total_companies = conn.execute("SELECT COUNT(DISTINCT company) FROM jobs").fetchone()[0]
    total_apps = conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0]
    conn.close()
    return render_template(
        "index.html",
        jobs=featured_jobs,
        stats={
            "jobs": total_jobs,
            "companies": total_companies,
            "applications": total_apps,
        },
    )


@app.route("/jobs")
def jobs_list():
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    job_type = request.args.get("job_type", "").strip()
    location = request.args.get("location", "").strip()

    query = "SELECT * FROM jobs WHERE 1=1"
    params = []

    if q:
        query += " AND (title LIKE ? OR company LIKE ? OR skills LIKE ? OR description LIKE ?)"
        like_q = f"%{q}%"
        params.extend([like_q, like_q, like_q, like_q])
    if category:
        query += " AND category = ?"
        params.append(category)
    if job_type:
        query += " AND job_type = ?"
        params.append(job_type)
    if location:
        query += " AND location LIKE ?"
        params.append(f"%{location}%")

    query += " ORDER BY id DESC"

    conn = get_db()
    jobs = conn.execute(query, params).fetchall()
    categories = [r[0] for r in conn.execute("SELECT DISTINCT category FROM jobs ORDER BY category").fetchall()]
    conn.close()

    return render_template(
        "jobs.html",
        jobs=jobs,
        categories=categories,
        filters={"q": q, "category": category, "job_type": job_type, "location": location},
    )


@app.route("/jobs/<int:job_id>")
def job_detail(job_id):
    conn = get_db()
    job = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if not job:
        conn.close()
        flash("Job listing not found.", "error")
        return redirect(url_for("jobs_list"))

    app_count = conn.execute("SELECT COUNT(*) FROM applications WHERE job_id = ?", (job_id,)).fetchone()[0]
    conn.close()
    skills_list = [s.strip() for s in job["skills"].split(",") if s.strip()]
    return render_template("job_detail.html", job=job, skills=skills_list, app_count=app_count)


@app.route("/jobs/<int:job_id>/apply", methods=["POST"])
def apply_job(job_id):
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    phone = request.form.get("phone", "").strip()
    portfolio_url = request.form.get("portfolio_url", "").strip()
    cover_note = request.form.get("cover_note", "").strip()

    if not name or not email or not phone or not cover_note:
        flash("Please fill in all required fields.", "error")
        return redirect(url_for("job_detail", job_id=job_id))

    conn = get_db()
    job = conn.execute("SELECT id, title FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if not job:
        conn.close()
        flash("Job not found.", "error")
        return redirect(url_for("jobs_list"))

    user_id = session.get("user_id")
    applied_at = datetime.now().strftime("%b %d, %Y %I:%M %p")
    conn.execute(
        """INSERT INTO applications (job_id, user_id, name, email, phone, portfolio_url, cover_note, status, applied_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, 'Pending', ?)""",
        (job_id, user_id, name, email, phone, portfolio_url, cover_note, applied_at),
    )
    conn.commit()
    conn.close()

    flash(f"Application submitted successfully for {job['title']}!", "success")
    return redirect(url_for("job_detail", job_id=job_id))


@app.route("/post-job", methods=["GET", "POST"])
@recruiter_required
def post_job():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        company = request.form.get("company", "").strip()
        location = request.form.get("location", "").strip()
        job_type = request.form.get("job_type", "Full-Time").strip()
        category = request.form.get("category", "Engineering").strip()
        salary = request.form.get("salary", "").strip()
        skills = request.form.get("skills", "").strip()
        description = request.form.get("description", "").strip()

        if not all([title, company, location, salary, skills, description]):
            flash("All fields are required to publish a job.", "error")
            return render_template("post_job.html")

        created_at = datetime.now().strftime("%b %d, %Y")
        conn = get_db()
        conn.execute(
            """INSERT INTO jobs
               (recruiter_id, title, company, location, job_type, category, salary, skills, description, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (session["user_id"], title, company, location, job_type, category, salary, skills, description, created_at),
        )
        conn.commit()
        conn.close()
        flash("New job published successfully!", "success")
        return redirect(url_for("dashboard"))

    return render_template("post_job.html")


@app.route("/dashboard")
@recruiter_required
def dashboard():
    conn = get_db()
    jobs = conn.execute(
        """SELECT j.*, COUNT(a.id) AS applicant_count
           FROM jobs j
           LEFT JOIN applications a ON j.id = a.job_id
           WHERE j.recruiter_id = ?
           GROUP BY j.id
           ORDER BY j.id DESC""",
        (session["user_id"],),
    ).fetchall()

    applications = conn.execute(
        """SELECT a.*, j.title AS job_title, j.company AS job_company
           FROM applications a
           JOIN jobs j ON a.job_id = j.id
           WHERE j.recruiter_id = ?
           ORDER BY a.id DESC""",
        (session["user_id"],),
    ).fetchall()
    conn.close()
    return render_template("dashboard.html", jobs=jobs, applications=applications)


@app.route("/applications/<int:app_id>/status", methods=["POST"])
@recruiter_required
def update_application_status(app_id):
    new_status = request.form.get("status", "Pending")
    if new_status not in ("Pending", "Shortlisted", "Rejected"):
        flash("Invalid status value.", "error")
        return redirect(url_for("dashboard"))

    conn = get_db()
    conn.execute("UPDATE applications SET status = ? WHERE id = ?", (new_status, app_id))
    conn.commit()
    conn.close()
    flash(f"Applicant status updated to {new_status}.", "success")
    return redirect(url_for("dashboard"))


@app.route("/jobs/<int:job_id>/delete", methods=["POST"])
@recruiter_required
def delete_job(job_id):
    conn = get_db()
    conn.execute("DELETE FROM applications WHERE job_id = ?", (job_id,))
    conn.execute("DELETE FROM jobs WHERE id = ? AND recruiter_id = ?", (job_id, session["user_id"]))
    conn.commit()
    conn.close()
    flash("Job listing deleted.", "info")
    return redirect(url_for("dashboard"))


@app.route("/my-applications")
@login_required
def my_applications():
    conn = get_db()
    apps = conn.execute(
        """SELECT a.*, j.title AS job_title, j.company AS job_company, j.location AS job_location
           FROM applications a
           JOIN jobs j ON a.job_id = j.id
           WHERE a.user_id = ? OR a.email = ?
           ORDER BY a.id DESC""",
        (session["user_id"], session["user_email"]),
    ).fetchall()
    conn.close()
    return render_template("my_applications.html", applications=apps)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "candidate")

        if not name or not email or len(password) < 4:
            flash("Please provide your name, email, and a password (min 4 characters).", "error")
            return render_template("register.html")

        if role not in ("candidate", "recruiter"):
            role = "candidate"

        conn = get_db()
        existing = conn.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            conn.close()
            flash("An account with this email already exists. Please log in.", "warning")
            return redirect(url_for("login"))

        created_at = datetime.now().strftime("%Y-%m-%d %H:%M")
        conn.execute(
            "INSERT INTO users (name, email, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
            (name, email, generate_password_hash(password), role, created_at),
        )
        conn.commit()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()

        session["user_id"] = user["id"]
        session["user_name"] = user["name"]
        session["user_email"] = user["email"]
        session["user_role"] = user["role"]
        flash(f"Welcome to HireFlow, {user['name']}!", "success")
        return redirect(url_for("dashboard" if role == "recruiter" else "jobs_list"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        conn.close()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["user_email"] = user["email"]
            session["user_role"] = user["role"]
            flash(f"Logged in as {user['name']}.", "success")
            next_url = request.args.get("next")
            if next_url:
                return redirect(next_url)
            return redirect(url_for("dashboard" if user["role"] == "recruiter" else "jobs_list"))

        flash("Invalid email or password. Try the demo accounts below!", "error")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))


@app.route("/about")
def about():
    return render_template("about.html")


# --- JSON API & DevOps Health Endpoints ---
@app.route("/health")
def health():
    return jsonify({"status": "ok", "service": "hireflow-job-portal"}), 200


@app.route("/api/jobs")
def api_jobs():
    conn = get_db()
    rows = conn.execute("SELECT id, title, company, location, job_type, category, salary FROM jobs ORDER BY id DESC").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows]), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)

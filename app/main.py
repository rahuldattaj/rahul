import os
import sqlite3
from dotenv import load_dotenv
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Request, Form, HTTPException, UploadFile, File
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR.parent / ".env")
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
DB_PATH = BASE_DIR / "portfolio.db"
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "rahul")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "change-me-now")
SESSION_SECRET = os.getenv("SESSION_SECRET", "dev-secret-change-before-deploy")

if DATABASE_URL:
    import psycopg
    from psycopg.rows import dict_row


def connect():
    """Use Neon PostgreSQL in deployment; use SQLite for local development."""
    if DATABASE_URL:
        raw = psycopg.connect(DATABASE_URL, row_factory=dict_row)
        return DatabaseConnection(raw, postgres=True)
    raw = sqlite3.connect(DB_PATH)
    raw.row_factory = sqlite3.Row
    return DatabaseConnection(raw, postgres=False)


class DatabaseConnection:
    def __init__(self, raw, postgres=False):
        self.raw = raw
        self.postgres = postgres

    def __enter__(self):
        self.raw.__enter__()
        return self

    def __exit__(self, exc_type, exc, tb):
        return self.raw.__exit__(exc_type, exc, tb)

    def execute(self, sql, params=()):
        if self.postgres:
            sql = sql.replace("?", "%s")
        return self.raw.execute(sql, params)


def init_db():
    with connect() as conn:
        if DATABASE_URL:
            conn.execute("""CREATE TABLE IF NOT EXISTS profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                name TEXT, role TEXT, tagline TEXT, location TEXT, about TEXT,
                email TEXT, whatsapp TEXT, instagram TEXT, availability TEXT,
                education TEXT, skills TEXT, languages TEXT, programming_languages TEXT, certifications TEXT
            )""")
            conn.execute("""CREATE TABLE IF NOT EXISTS projects (
                id BIGSERIAL PRIMARY KEY,
                title TEXT NOT NULL, category TEXT DEFAULT '', description TEXT DEFAULT '',
                url TEXT DEFAULT ''
            )""")
        else:
            conn.execute("""CREATE TABLE IF NOT EXISTS profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                name TEXT, role TEXT, tagline TEXT, location TEXT, about TEXT,
                email TEXT, whatsapp TEXT, instagram TEXT, availability TEXT,
                education TEXT, skills TEXT, languages TEXT, programming_languages TEXT, certifications TEXT
            )""")
            conn.execute("""CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL, category TEXT DEFAULT '', description TEXT DEFAULT '',
                url TEXT DEFAULT ''
            )""")

        # Store the display picture in the database so it survives Render restarts.
        if DATABASE_URL:
            conn.execute("ALTER TABLE profile ADD COLUMN IF NOT EXISTS portrait_image BYTEA")
            conn.execute("ALTER TABLE profile ADD COLUMN IF NOT EXISTS portrait_mime TEXT")
            conn.execute("ALTER TABLE profile ADD COLUMN IF NOT EXISTS programming_languages TEXT")
        else:
            columns = {row[1] for row in conn.execute("PRAGMA table_info(profile)").fetchall()}
            if "portrait_image" not in columns:
                conn.execute("ALTER TABLE profile ADD COLUMN portrait_image BLOB")
            if "portrait_mime" not in columns:
                conn.execute("ALTER TABLE profile ADD COLUMN portrait_mime TEXT")
            if "programming_languages" not in columns:
                conn.execute("ALTER TABLE profile ADD COLUMN programming_languages TEXT")

        # Populate the new field for existing installations without overwriting user edits.
        conn.execute("UPDATE profile SET programming_languages=? WHERE id=1 AND (programming_languages IS NULL OR programming_languages='')",
                     (DEFAULT_PROFILE["programming_languages"],))

        row = conn.execute("SELECT id FROM profile WHERE id=1").fetchone()
        if not row:
            cols = ", ".join(DEFAULT_PROFILE.keys())
            marks = ", ".join("?" for _ in DEFAULT_PROFILE)
            conn.execute(f"INSERT INTO profile (id, {cols}) VALUES (1, {marks})",
                         tuple(DEFAULT_PROFILE.values()))
        count = conn.execute("SELECT COUNT(*) AS n FROM projects").fetchone()["n"]
        if count == 0:
            conn.execute("INSERT INTO projects (title,category,description,url) VALUES (?,?,?,?)",
                         ("Personal edits", "VIDEO / VISUALS", "A space for the edits and visual experiments I create for the joy of making.", ""))
            conn.execute("INSERT INTO projects (title,category,description,url) VALUES (?,?,?,?)",
                         ("AI image experiments", "GENERATIVE ART", "Exploring ideas, styles and visual concepts with AI image-generation tools.", ""))


DEFAULT_PROFILE = {
    "name": "Rahul Datta Juturu",
    "role": "B.Tech Student · CSE (AI & ML)",
    "tagline": "I turn ideas into visuals, and curiosity into skills.",
    "location": "India",
    "about": "I’m Rahul, a third-year B.Tech student in Computer Science and Engineering (Artificial Intelligence & Machine Learning). I enjoy exploring creative tools and making visual edits in my free time. Video editing and image creation are personal creative outlets that let me experiment, learn and express ideas.",
    "email": "",
    "whatsapp": "",
    "instagram": "",
    "availability": "Open to learning, collaborations and creative conversations",
    "education": "B.Tech — CSE (AI & ML)|2024–2028|Currently pursuing · Third year\nIntermediate — Narayana, Proddatur|2022–2024|Completed\nSchooling — Montessori, Kurnool|5th to 10th grade|Completed 10th in 2022",
    "skills": "Video Editing\nAI Image Generation\nPhoto Editing\nCreative Visual Storytelling",
    "languages": "English\nTelugu",
    "programming_languages": "Python\nC\nJava",
    "certifications": "No certifications yet — currently focused on my B.Tech degree and building practical skills."
}

app = FastAPI(title="Rahul Datta Juturu | Portfolio")
app.add_middleware(SessionMiddleware, secret_key=SESSION_SECRET, same_site="lax", https_only=bool(DATABASE_URL))
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")

init_db()


def get_data():
    with connect() as conn:
        profile = dict(conn.execute("SELECT * FROM profile WHERE id=1").fetchone())
        projects = [dict(r) for r in conn.execute("SELECT * FROM projects ORDER BY id DESC")]
    return profile, projects


def admin_required(request: Request):
    if not request.session.get("admin"):
        raise HTTPException(status_code=401, detail="Please sign in at /admin/login")


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    profile, projects = get_data()
    return templates.TemplateResponse(request=request, name="index.html", context={"profile": profile, "projects": projects})


@app.get("/admin", response_class=HTMLResponse)
async def admin(request: Request):
    if not request.session.get("admin"):
        return RedirectResponse("/admin/login", status_code=303)
    profile, projects = get_data()
    return templates.TemplateResponse(request=request, name="admin.html", context={
        "profile": profile, "projects": projects, "saved": request.query_params.get("saved")
    })


@app.get("/admin/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse(request=request, name="login.html", context={"error": None})


@app.post("/admin/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...)):
    if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
        request.session["admin"] = True
        return RedirectResponse("/admin", status_code=303)
    return templates.TemplateResponse(request=request, name="login.html", context={"error": "Incorrect username or password."}, status_code=401)


@app.post("/admin/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/", status_code=303)


@app.get("/profile/image")
async def profile_image():
    with connect() as conn:
        row = conn.execute("SELECT portrait_image, portrait_mime FROM profile WHERE id=1").fetchone()
    if not row or not row["portrait_image"]:
        raise HTTPException(status_code=404, detail="No display picture uploaded")
    return Response(content=bytes(row["portrait_image"]), media_type=row["portrait_mime"] or "image/jpeg",
                    headers={"Cache-Control": "no-store"})


@app.post("/admin/profile-image")
async def upload_profile_image(request: Request, image: UploadFile = File(...)):
    admin_required(request)
    allowed = {"image/jpeg", "image/png", "image/webp"}
    if image.content_type not in allowed:
        raise HTTPException(status_code=400, detail="Please upload a JPG, PNG, or WEBP image.")
    data = await image.read(5 * 1024 * 1024 + 1)
    if not data or len(data) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image must be smaller than 5 MB.")
    signatures = {"image/jpeg": data.startswith(b"\xff\xd8\xff"),
                  "image/png": data.startswith(b"\x89PNG\r\n\x1a\n"),
                  "image/webp": len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"}
    if not signatures.get(image.content_type, False):
        raise HTTPException(status_code=400, detail="The selected file is not a valid image of that type.")
    with connect() as conn:
        conn.execute("UPDATE profile SET portrait_image=?, portrait_mime=? WHERE id=1",
                     (data, image.content_type))
    return RedirectResponse("/admin?saved=1", status_code=303)


@app.post("/admin/profile")
async def save_profile(
    request: Request,
    name: str = Form(...), role: str = Form(""), tagline: str = Form(""),
    location: str = Form(""), about: str = Form(""), email: str = Form(""),
    whatsapp: str = Form(""), instagram: str = Form(""), availability: str = Form(""),
    education: str = Form(""), skills: str = Form(""), languages: str = Form(""),
    programming_languages: str = Form(""), certifications: str = Form("")
):
    admin_required(request)
    values = (name, role, tagline, location, about, email, whatsapp, instagram,
              availability, education, skills, languages, programming_languages, certifications)
    with connect() as conn:
        conn.execute("""UPDATE profile SET name=?, role=?, tagline=?, location=?, about=?,
            email=?, whatsapp=?, instagram=?, availability=?, education=?, skills=?,
            languages=?, programming_languages=?, certifications=? WHERE id=1""", values)
    return RedirectResponse("/admin?saved=1", status_code=303)


@app.post("/admin/projects")
async def add_project(request: Request, title: str = Form(...), category: str = Form(""),
                      description: str = Form(""), url: str = Form("")):
    admin_required(request)
    with connect() as conn:
        conn.execute("INSERT INTO projects (title,category,description,url) VALUES (?,?,?,?)",
                     (title, category, description, url))
    return RedirectResponse("/admin?saved=1#projects", status_code=303)


@app.post("/admin/projects/{project_id}/delete")
async def delete_project(request: Request, project_id: int):
    admin_required(request)
    with connect() as conn:
        conn.execute("DELETE FROM projects WHERE id=?", (project_id,))
    return RedirectResponse("/admin?saved=1#projects", status_code=303)

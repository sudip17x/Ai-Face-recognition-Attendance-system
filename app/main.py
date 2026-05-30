"""
AI Face Recognition Attendance System
FastAPI Application Entry Point
"""

import logging
import os
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import Base, engine, check_db_connection, SessionLocal
from app.auth import seed_default_admin
from app.utils import ensure_directories
from app.routers import employee, attendance
from app.routers.auth import router as auth_router

# ── Logging ───────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


# ── Lifespan ──────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup → run app → shutdown."""
    logger.info("=" * 60)
    logger.info("  AI Face Recognition Attendance System")
    logger.info(f"  Version : {settings.app_version}")
    logger.info(f"  Started : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)

    # 1. Verify DB connection
    if not check_db_connection():
        logger.critical(
            "Cannot connect to MySQL. "
            "Ensure MySQL is running and DATABASE_URL in .env is correct."
        )

    # 2. Create tables
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("[OK] Database tables created/verified.")
    except Exception as exc:
        logger.error(f"[ERROR] Table creation failed: {exc}")

    # 3. Seed default admin
    try:
        db = SessionLocal()
        seed_default_admin(db)
        db.close()
    except Exception as exc:
        logger.error(f"Admin seed failed: {exc}")

    # 4. Ensure directories exist
    ensure_directories()

    logger.info(f"[READY] Server ready   -> http://127.0.0.1:{settings.app_port}")
    logger.info(f"[DOCS]  Swagger UI     -> http://127.0.0.1:{settings.app_port}/docs")
    logger.info(f"[REDOC] ReDoc          -> http://127.0.0.1:{settings.app_port}/redoc")
    logger.info("-" * 60)

    yield

    logger.info("[SHUTDOWN] Shutting down AI Attendance System...")


# ── App Factory ───────────────────────────────────────────────────────────────

app = FastAPI(
    title="AI Face Recognition Attendance System",
    description="""
## 🎯 AI-Powered Attendance Management

A production-ready attendance system using **real-time facial recognition** to
automatically mark employee attendance without any manual input.

### ✨ Key Features
- 🔐 **JWT Authentication** — Secure admin access via Bearer tokens
- 👤 **Employee Management** — Full CRUD with face image upload
- 🤖 **AI Face Recognition** — Powered by `face_recognition` + OpenCV
- 📊 **Analytics Dashboard** — Daily, monthly, and per-employee reports
- 📥 **Data Export** — CSV and Excel downloads
- 🐳 **Docker Ready** — Container-based deployment

### 🔑 Default Admin Credentials
Use the **Authorize** button above (🔒) or call `POST /auth/login`:
- **Username:** `admin`
- **Password:** `admin123`

> ⚠️ Change the password immediately after first login in production.

### 📡 Quick API Flow
1. `POST /auth/login` → Get JWT token
2. `POST /employees/register` → Register employee + upload face image
3. `POST /attendance/mark` → Submit base64 camera frame to mark attendance
4. `GET /attendance/today` → View today's dashboard
5. `GET /attendance/export-csv` → Download CSV report
    """,
    version=settings.app_version,
    contact={"name": "AI Attendance System", "email": "admin@company.com"},
    license_info={"name": "MIT"},
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)


# ── Middleware ────────────────────────────────────────────────────────────────

app.add_middleware(GZipMiddleware, minimum_size=1000)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log every request with method, path, status, and timing."""
    start = datetime.now(timezone.utc)
    response = await call_next(request)
    ms = (datetime.now(timezone.utc) - start).total_seconds() * 1000
    logger.info(f"{request.method:6} {request.url.path:<40} -> {response.status_code} ({ms:.0f}ms)")
    return response


# ── Exception Handlers ────────────────────────────────────────────────────────

@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    return JSONResponse(
        status_code=404,
        content={
            "success": False,
            "message": f"Endpoint '{request.url.path}' not found.",
            "hint": f"Visit http://127.0.0.1:{settings.app_port}/docs for all available endpoints.",
        },
    )


@app.exception_handler(500)
async def server_error_handler(request: Request, exc):
    logger.exception(f"Unhandled error on {request.method} {request.url.path}")
    return JSONResponse(
        status_code=500,
        content={"success": False, "message": "Internal server error. Please try again."},
    )


# ── Static Files ──────────────────────────────────────────────────────────────

os.makedirs("static", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")


# ── Routers ───────────────────────────────────────────────────────────────────

app.include_router(auth_router)
app.include_router(employee.router)
app.include_router(attendance.router)


# ── Root Endpoints ────────────────────────────────────────────────────────────

@app.get("/", tags=["Frontend"], include_in_schema=False)
def frontend():
    """Serve the frontend SPA."""
    return FileResponse("static/index.html")


@app.get("/api/info", tags=["Health"], summary="System info & API endpoint map")
def api_info():
    """API information and endpoint map."""
    return {
        "status": "healthy",
        "system": settings.app_name,
        "version": settings.app_version,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "endpoints": {
            "docs":        "/docs",
            "redoc":       "/redoc",
            "frontend":    "/",
            "health":      "/health",
            "login":       "POST /auth/login",
            "me":          "GET  /auth/me",
            "employees":   "GET  /employees/",
            "register":    "POST /employees/register",
            "mark":        "POST /attendance/mark",
            "today":       "GET  /attendance/today",
            "report":      "GET  /attendance/report",
            "analytics":   "GET  /attendance/analytics",
            "export_csv":  "GET  /attendance/export-csv",
            "export_xlsx": "GET  /attendance/export-excel",
        },
    }


@app.get("/health", tags=["Health"], summary="Database & system health check")
def health_check():
    """Verify database connectivity and system status."""
    db_ok = check_db_connection()
    return {
        "status": "healthy" if db_ok else "degraded",
        "version": settings.app_version,
        "database": "connected" if db_ok else "disconnected",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }

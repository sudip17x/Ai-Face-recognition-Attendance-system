# 📘 Face Recognition Attendance System: Step-by-Step Implementation Guide

This document provides a complete, step-by-step implementation guide for the **AI Face Recognition Attendance System**. It covers the architecture, data models, utility libraries, face recognition pipeline, API endpoints, and the premium Single-Page Application (SPA) frontend. Every file is presented with its complete source code and a detailed explanation of its purpose and functionality.

---

## 🏗️ System Architecture

```
                               ┌────────────────────────────────┐
                               │     Client / Camera Terminal   │
                               └───────────────┬────────────────┘
                                               │
                                               │ HTTP / JSON / Base64 Image
                                               ▼
                               ┌────────────────────────────────┐
                               │    FastAPI Backend (Uvicorn)   │
                               └───────────────┬────────────────┘
                                               │
             ┌─────────────────────────┼─────────────────────────┐
             │                         │                         │
             ▼                         ▼                         ▼
 ┌──────────────────────┐   ┌──────────────────────┐   ┌──────────────────────┐
 │   JWT Auth & Bcrypt  │   │ OpenCV & Dlib Face   │   │  SQLAlchemy ORM      │
 │  (app/auth.py)       │   │ (app/recognition.py) │   │  (app/database.py)   │
 └──────────────────────┘   └──────────────────────┘   └──────────┬───────────┘
                                                                  │
                                                                  ▼
                                                       ┌──────────────────┐
                                                       │ MySQL 8 Database │
                                                       └──────────────────┘
```

The system is split into two major layers:
1. **FastAPI Backend**: Built with Python, SQLAlchemy, OpenCV, and the `face_recognition` library. It exposes REST endpoints for employee management, reports, analytics, and biometric face registration & matching.
2. **SPA Frontend**: A vanilla HTML5/JavaScript interface styled with a premium dark-themed CSS layout. It communicates with the backend using JSON API endpoints secured by JWT Bearer tokens and captures camera feeds using the HTML5 MediaDevices API.

---

## 📁 Repository Structure

```
face-recognition-attendance/
│
├── app/
│   ├── __init__.py
│   ├── main.py           # FastAPI app entry point, lifespan, & middleware
│   ├── config.py         # App configuration loaded from .env
│   ├── database.py       # SQLAlchemy engine & session factory
│   ├── models.py         # SQLAlchemy DB models (Admin, Employee, Attendance)
│   ├── schemas.py        # Pydantic schemas for request & response validation
│   ├── auth.py           # JWT generation, token validation, password hashing
│   ├── recognition.py    # OpenCV & face_recognition wrapper
│   ├── utils.py          # File handlers, base64 image decoders, CSV/Excel helpers
│   └── routers/
│       ├── auth.py       # Login routes & admin creation
│       ├── employee.py   # Employee CRUD & face registration
│       └── attendance.py # Attendance tracking, reports, manual edits
│
├── scripts/
│   ├── camera_test.py    # Camera troubleshooting & manual API verification
│   └── db_seed.py        # Database creation and superadmin seeding tool
│
├── static/
│   ├── index.html        # Main Single-Page Application HTML
│   ├── css/
│   │   └── app.css       # Premium CSS dark theme styles
│   └── js/
│       ├── api.js        # API client utility wrapper with authentication headers
│       └── app.js        # SPA Router, video streaming logic, and page controls
│
├── init.sql              # MySQL initialization script
├── Dockerfile            # Container configuration
├── docker-compose.yml    # Service orchestration
├── requirements.txt      # Python dependencies list
└── README.md             # Standard quick start guide
```

---

## 📦 Dependencies & Configurations

### 1. `requirements.txt`
All python package dependencies for web frameworks, computer vision, data manipulation, validation, and security.

```txt
# Web Framework
fastapi==0.111.0
uvicorn[standard]==0.29.0

# Computer Vision & Face Recognition
opencv-python==4.9.0.80
face_recognition==1.3.0
numpy==1.26.4
Pillow==10.3.0

# Database
sqlalchemy==2.0.30
mysql-connector-python==8.4.0
alembic==1.13.1

# Authentication
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4

# Validation & Settings
pydantic==2.7.1
pydantic[email]==2.7.1
pydantic-settings==2.2.1
email-validator==2.1.1

# File Handling
python-multipart==0.0.9
python-dotenv==1.0.1

# Data & Reporting
pandas==2.2.2
openpyxl==3.1.2

# Utilities
python-dateutil==2.9.0
pytz==2024.1
```

### 2. Environment Configuration File (`.env`)
Stores app configuration variables. Create this file in your root directory.

```env
# Database Connection String
DATABASE_URL=mysql+mysqlconnector://root:password@localhost:3306/attendance_system

# Database Connection Components
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_DATABASE=attendance_system
MYSQL_USER=root
MYSQL_ROOT_PASSWORD=password

# JWT Authentication Configuration
SECRET_KEY=yoursecretkeyshouldbeverysafeandlongandcustom
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=480

# Seed Admin Account
ADMIN_USERNAME=admin
ADMIN_PASSWORD=admin123
ADMIN_EMAIL=admin@company.com

# Biometrics
FACE_TOLERANCE=0.5
MIN_FACE_CONFIDENCE=0.6

# Work Rules (24-hour format)
WORK_START_TIME=09:00
LATE_THRESHOLD_MINUTES=15
```

---

## 🛠️ Step-by-Step Implementation

### Step 1: Configuration Manager
`app/config.py` loads and parses variables from the `.env` file using Pydantic Settings.

```python
"""
AI Face Recognition Attendance System
Configuration Management
"""

from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    # Application
    app_name: str = "AI Face Recognition Attendance System"
    app_version: str = "1.0.0"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_reload: bool = True
    debug: bool = False

    # ── Database ─────────────────────────────────────────────
    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_database: str = "attendance_system"
    mysql_user: str = "root"
    mysql_root_password: str  # Required — no default

    # Full DSN — override in .env if needed; otherwise built from components
    database_url: Optional[str] = None

    def get_database_url(self) -> str:
        """Return DATABASE_URL from .env or build it from individual components."""
        if self.database_url:
            return self.database_url
        return (
            f"mysql+mysqlconnector://{self.mysql_user}:{self.mysql_root_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
        )

    # ── JWT — no insecure defaults ────────────────────────
    secret_key: str  # Required — no default
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480

    # ── Default Admin — no insecure defaults ────────────────
    admin_username: str = "admin"
    admin_password: str  # Required — no default
    admin_email: str = "admin@company.com"

    # ── Storage ──────────────────────────────────
    images_dir: str = "images"
    static_dir: str = "static"

    # ── Face Recognition ─────────────────────────────
    face_tolerance: float = 0.5
    min_face_confidence: float = 0.6

    # ── Attendance Rules ────────────────────────────
    work_start_time: str = "09:00"
    late_threshold_minutes: int = 15

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
```

---

### Step 2: Database Setup & Connections
`app/database.py` manages SQLAlchemy engines, connection pooling (pre-ping for MySQL reconnections), and database dependency injection.

```python
"""
AI Face Recognition Attendance System
Database Configuration & Session Management
"""

from sqlalchemy import create_engine, event, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import QueuePool
from typing import Generator
import logging

from app.config import settings

logger = logging.getLogger(__name__)

# ── Engine ──────────────────────────────────────────────────────────────────
engine = create_engine(
    settings.get_database_url(),
    poolclass=QueuePool,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,          # Reconnect on stale connections
    pool_recycle=3600,           # Recycle connections every hour
    echo=settings.debug,         # Log SQL only in debug mode
)

# ── Session Factory ──────────────────────────────────────────────────────────
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

# ── Declarative Base ─────────────────────────────────────────────────────────
Base = declarative_base()


# ── Dependency ───────────────────────────────────────────────────────────────
def get_db() -> Generator:
    """
    FastAPI dependency that provides a database session per request.
    Automatically closes the session when the request is done.
    """
    db = SessionLocal()
    try:
        yield db
    except Exception as exc:
        logger.error(f"Database session error: {exc}")
        db.rollback()
        raise
    finally:
        db.close()


def check_db_connection() -> bool:
    """Verify database connectivity on startup."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("[OK] Database connection established successfully.")
        return True
    except Exception as exc:
        logger.error(f"[ERROR] Database connection failed: {exc}")
        return False
```

---

### Step 3: Database Models (SQLAlchemy ORM)
`app/models.py` holds database schemas for admins, employees (storing 128-dimensional face vectors inside a text field serialized as JSON), and daily check-in/out records.

```python
"""
AI Face Recognition Attendance System
SQLAlchemy ORM Models
"""

from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Date,
    Boolean, Float, ForeignKey, Enum, UniqueConstraint
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum

from app.database import Base


# ── Enums ────────────────────────────────────────────────────────────────────

class AttendanceStatus(str, enum.Enum):
    PRESENT = "Present"
    LATE = "Late"
    ABSENT = "Absent"
    HALF_DAY = "Half Day"


class Department(str, enum.Enum):
    ENGINEERING = "Engineering"
    MARKETING = "Marketing"
    SALES = "Sales"
    HR = "HR"
    FINANCE = "Finance"
    OPERATIONS = "Operations"
    IT = "IT"
    MANAGEMENT = "Management"
    OTHER = "Other"


# ── Employee Model ────────────────────────────────────────────────────────────

class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    employee_code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    phone = Column(String(20), nullable=True)
    department = Column(String(100), nullable=True)
    position = Column(String(100), nullable=True)

    # Face Recognition Data
    face_encoding = Column(Text(length=65535), nullable=True)   # JSON-serialized numpy array
    image_path = Column(String(500), nullable=True)             # Path to stored image
    face_registered = Column(Boolean, default=False)

    # Status
    is_active = Column(Boolean, default=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    attendance_records = relationship(
        "Attendance",
        back_populates="employee",
        cascade="all, delete-orphan",
        lazy="dynamic",
    )

    def __repr__(self) -> str:
        return f"<Employee id={self.id} code={self.employee_code} name={self.name}>"


# ── Attendance Model ──────────────────────────────────────────────────────────

class Attendance(Base):
    __tablename__ = "attendance"

    __table_args__ = (
        UniqueConstraint("employee_id", "attendance_date", name="uq_employee_date"),
    )

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    employee_id = Column(
        Integer, ForeignKey("employees.id", ondelete="CASCADE"), nullable=False, index=True
    )

    check_in = Column(DateTime(timezone=True), nullable=True)
    check_out = Column(DateTime(timezone=True), nullable=True)
    attendance_date = Column(Date, nullable=False, index=True)

    status = Column(
        Enum(AttendanceStatus),
        default=AttendanceStatus.PRESENT,
        nullable=False,
    )

    # Recognition confidence score (0.0 - 1.0)
    confidence_score = Column(Float, nullable=True)

    notes = Column(Text, nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    employee = relationship("Employee", back_populates="attendance_records")

    def __repr__(self) -> str:
        return (
            f"<Attendance id={self.id} "
            f"employee_id={self.employee_id} "
            f"date={self.attendance_date} "
            f"status={self.status}>"
        )


# ── Admin Model ───────────────────────────────────────────────────────────────

class Admin(Base):
    __tablename__ = "admins"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    email = Column(String(150), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(150), nullable=True)
    is_active = Column(Boolean, default=True)
    is_superadmin = Column(Boolean, default=False)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_login = Column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return f"<Admin id={self.id} username={self.username}>"
```

---

### Step 4: Data Validation Schemas (Pydantic)
`app/schemas.py` provides schemas used to validate all parameters entering or leaving endpoints.

```python
"""
AI Face Recognition Attendance System
Pydantic Schemas for Request/Response Validation
"""

from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Any
from datetime import datetime, date


# ── Enums ─────────────────────────────────────────────────────────────────────

class AttendanceStatusEnum(str):
    PRESENT = "Present"
    LATE = "Late"
    ABSENT = "Absent"
    HALF_DAY = "Half Day"


# ── Base Config ───────────────────────────────────────────────────────────────

class BaseSchema(BaseModel):
    class Config:
        from_attributes = True
        use_enum_values = True


# ═══════════════════════════════════════════════════════
#  EMPLOYEE SCHEMAS
# ═══════════════════════════════════════════════════════

class EmployeeCreate(BaseSchema):
    employee_code: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=100)
    email: EmailStr
    phone: Optional[str] = Field(None, max_length=20)
    department: Optional[str] = Field(None, max_length=100)
    position: Optional[str] = Field(None, max_length=100)


class EmployeeUpdate(BaseSchema):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=20)
    department: Optional[str] = Field(None, max_length=100)
    position: Optional[str] = Field(None, max_length=100)
    is_active: Optional[bool] = None


class EmployeeResponse(BaseSchema):
    id: int
    employee_code: str
    name: str
    email: str
    phone: Optional[str]
    department: Optional[str]
    position: Optional[str]
    face_registered: bool
    image_path: Optional[str]
    is_active: bool
    created_at: datetime


class EmployeeListResponse(BaseSchema):
    total: int
    employees: List[EmployeeResponse]


class FaceRegistrationResponse(BaseSchema):
    success: bool
    employee_id: int
    employee_name: str
    message: str


# ═══════════════════════════════════════════════════════
#  ATTENDANCE SCHEMAS
# ═══════════════════════════════════════════════════════

class AttendanceMarkRequest(BaseSchema):
    image_base64: str = Field(
        ...,
        description="Base64-encoded JPEG/PNG image captured from camera",
    )


class AttendanceResponse(BaseSchema):
    id: int
    employee_id: int
    employee_name: str
    employee_code: str
    department: Optional[str]
    check_in: Optional[datetime]
    check_out: Optional[datetime]
    attendance_date: date
    status: str
    confidence_score: Optional[float]
    notes: Optional[str]


class AttendanceMarkResponse(BaseSchema):
    success: bool
    message: str
    employee_id: Optional[int] = None
    employee_name: Optional[str] = None
    employee_code: Optional[str] = None
    action: Optional[str] = None          # "check_in" | "check_out"
    timestamp: Optional[datetime] = None
    confidence_score: Optional[float] = None
    status: Optional[str] = None


class AttendanceCheckoutResponse(BaseSchema):
    success: bool
    message: str
    employee_id: int
    check_out: datetime


class DailyAttendanceSummary(BaseSchema):
    attendance_date: date
    total_employees: int
    present: int
    late: int
    absent: int
    attendance_rate: float


class AttendanceReportResponse(BaseSchema):
    summary: DailyAttendanceSummary
    records: List[AttendanceResponse]


class AttendanceManualLog(BaseSchema):
    employee_id: int
    attendance_date: date
    check_in: Optional[datetime] = None
    check_out: Optional[datetime] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class EmployeeMonthlyBreakdownItem(BaseSchema):
    month: int
    present_days: int
    late_days: int
    absent_days: int
    attendance_percentage: float


class EmployeeYearlyStats(BaseSchema):
    year: int
    total_expected_days: int
    present_days: int
    late_days: int
    absent_days: int
    attendance_percentage: float


class EmployeeDetailAnalyticsResponse(BaseSchema):
    yearly_stats: EmployeeYearlyStats
    monthly_breakdown: List[EmployeeMonthlyBreakdownItem]
    monthly_records: List[AttendanceResponse]


class MonthlyAnalyticsItem(BaseSchema):
    employee_id: int
    employee_name: str
    employee_code: str
    department: Optional[str]
    total_days: int
    present_days: int
    late_days: int
    absent_days: int
    attendance_percentage: float


class MonthlyAnalyticsResponse(BaseSchema):
    month: int
    year: int
    working_days: int
    analytics: List[MonthlyAnalyticsItem]


# ═══════════════════════════════════════════════════════
#  AUTH SCHEMAS
# ═══════════════════════════════════════════════════════

class AdminLoginRequest(BaseSchema):
    username: str
    password: str


class TokenResponse(BaseSchema):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    admin_username: str


class AdminResponse(BaseSchema):
    id: int
    username: str
    email: str
    full_name: Optional[str]
    is_active: bool
    is_superadmin: bool
    created_at: datetime
    last_login: Optional[datetime]


class AdminCreate(BaseSchema):
    username: str = Field(..., min_length=3, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6)
    full_name: Optional[str] = None
    is_superadmin: bool = False


# ═══════════════════════════════════════════════════════
#  COMMON SCHEMAS
# ═══════════════════════════════════════════════════════

class MessageResponse(BaseSchema):
    success: bool
    message: str
    data: Optional[Any] = None
```

---

### Step 5: JWT & Bcrypt Authentication Logic
`app/auth.py` provides password hashing using `bcrypt` and JWT token signing and parsing using `python-jose`.

```python
"""
AI Face Recognition Attendance System
JWT Authentication & Authorization
"""

from datetime import datetime, timedelta, timezone
from typing import Optional
import logging

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app import models

logger = logging.getLogger(__name__)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


# ── Password Utilities ────────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    """Hash a plain-text password using bcrypt."""
    pw_bytes = password.encode('utf-8')
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pw_bytes, salt).decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against its bcrypt hash."""
    try:
        pw_bytes = plain_password.encode('utf-8')
        hash_bytes = hashed_password.encode('utf-8')
        return bcrypt.checkpw(pw_bytes, hash_bytes)
    except Exception:
        return False


# ── JWT Utilities ─────────────────────────────────────────────────────────────

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a signed JWT access token."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )
    to_encode.update({
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "access",
    })
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


def decode_token(token: str) -> dict:
    """Decode and validate a JWT token."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials. Please log in again.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        username: Optional[str] = payload.get("sub")
        if username is None:
            raise credentials_exception
        return payload
    except JWTError as exc:
        logger.warning(f"JWT decode error: {exc}")
        raise credentials_exception


# ── Dependencies ──────────────────────────────────────────────────────────────

def get_current_admin(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> models.Admin:
    """Extract and validate the JWT, returning the database Admin object."""
    payload = decode_token(token)
    username: str = payload.get("sub")

    admin = db.query(models.Admin).filter(
        models.Admin.username == username,
        models.Admin.is_active == True,
    ).first()

    if admin is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin account not found or deactivated.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return admin


def get_superadmin(
    current_admin: models.Admin = Depends(get_current_admin),
) -> models.Admin:
    """Dependency that additionally requires superadmin privileges."""
    if not current_admin.is_superadmin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Superadmin privileges required for this action.",
        )
    return current_admin


# ── Admin Service ─────────────────────────────────────────────────────────────

def authenticate_admin(db: Session, username: str, password: str) -> Optional[models.Admin]:
    """Verify admin credentials and log the login event."""
    admin = db.query(models.Admin).filter(
        models.Admin.username == username,
        models.Admin.is_active == True,
    ).first()

    if not admin:
        logger.warning(f"Login attempt for unknown username: {username}")
        return None

    if not verify_password(password, admin.hashed_password):
        logger.warning(f"Failed login attempt for admin: {username}")
        return None

    # Update last login timestamp
    admin.last_login = datetime.now(timezone.utc)
    db.commit()

    logger.info(f"Admin '{username}' logged in successfully.")
    return admin


def seed_default_admin(db: Session) -> None:
    """Seed system database with default superadmin credentials if it is empty."""
    existing = db.query(models.Admin).filter(
        models.Admin.username == settings.admin_username
    ).first()

    if not existing:
        admin = models.Admin(
            username=settings.admin_username,
            email=settings.admin_email,
            hashed_password=hash_password(settings.admin_password),
            full_name="System Administrator",
            is_superadmin=True,
            is_active=True,
        )
        db.add(admin)
        db.commit()
        logger.info(
            f"[OK] Default admin created - username: '{settings.admin_username}'."
        )
    else:
        logger.info(f"Admin '{settings.admin_username}' already exists. Skipping seed.")
```

---

### Step 6: Utility Functions & File Handling
`app/utils.py` contains image file validation, conversion to RGB/JPEG format, base64 image decoding, face vector serialization, and report exports to CSV/Excel formats.

```python
"""
AI Face Recognition Attendance System
Utility Functions — Image Storage, CSV Export, Encoding Serialization
"""

import os
import io
import json
import base64
import logging
import re
from datetime import datetime, date
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np
import pandas as pd
from PIL import Image
from fastapi import HTTPException, UploadFile, status

from app.config import settings

logger = logging.getLogger(__name__)

# ── Directory Setup ───────────────────────────────────────────────────────────

IMAGES_DIR = Path(settings.images_dir)
STATIC_DIR = Path(settings.static_dir)

def ensure_directories() -> None:
    """Create required directories if they don't exist."""
    IMAGES_DIR.mkdir(parents=True, exist_ok=True)
    STATIC_DIR.mkdir(parents=True, exist_ok=True)
    logger.info(f"Storage directories ready: {IMAGES_DIR}, {STATIC_DIR}")


# ── Image Utilities ───────────────────────────────────────────────────────────

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
MAX_IMAGE_SIZE_MB = 10


async def save_employee_image(file: UploadFile, employee_code: str) -> str:
    """Validate and save an uploaded employee face image."""
    if file.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid image type '{file.content_type}'. Allowed: JPEG, PNG, WEBP.",
        )

    contents = await file.read()

    # Validate file size
    size_mb = len(contents) / (1024 * 1024)
    if size_mb > MAX_IMAGE_SIZE_MB:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Image too large ({size_mb:.1f} MB). Maximum: {MAX_IMAGE_SIZE_MB} MB.",
        )

    # Validate it's a real image via Pillow
    try:
        img = Image.open(io.BytesIO(contents))
        img.verify()
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is not a valid image.",
        )

    # Re-open after verify (verify closes the file)
    img = Image.open(io.BytesIO(contents))

    # Convert to RGB and resize if needed to keep database fast
    img = img.convert("RGB")
    if max(img.size) > 1920:
        img.thumbnail((1920, 1920), Image.LANCZOS)

    # Build filename
    ensure_directories()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{employee_code}_{timestamp}.jpg"
    filepath = IMAGES_DIR / filename

    img.save(str(filepath), "JPEG", quality=90)
    logger.info(f"Employee image saved: {filepath}")

    return str(filepath)


def decode_base64_image(image_base64: str) -> np.ndarray:
    """Decode base64 image (with/without Data URI prefix) into a numpy RGB array."""
    try:
        if "," in image_base64:
            image_base64 = image_base64.split(",", 1)[1]

        # Pad to multiple of 4 if needed
        padding = 4 - len(image_base64) % 4
        if padding != 4:
            image_base64 += "=" * padding

        image_bytes = base64.b64decode(image_base64)
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        return np.array(image)
    except Exception as exc:
        logger.error(f"Base64 image decode error: {exc}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid base64 image data. Ensure the image is properly encoded.",
        )


# ── Encoding Serialization ────────────────────────────────────────────────────

def serialize_encoding(encoding: np.ndarray) -> str:
    """Serialize a numpy face encoding to a JSON string for DB storage."""
    return json.dumps(encoding.tolist())


def deserialize_encoding(encoding_str: str) -> np.ndarray:
    """Deserialize a JSON string back to a numpy face encoding."""
    return np.array(json.loads(encoding_str))


# ── Attendance Status Logic ───────────────────────────────────────────────────

def compute_attendance_status(check_in_time: datetime) -> str:
    """Determine attendance status ('Present' vs 'Late') based on company rules."""
    from datetime import time as dtime
    h, m = map(int, settings.work_start_time.split(":"))
    work_start = dtime(h, m)

    from datetime import timedelta
    from datetime import datetime as dt
    late_cutoff = (
        dt.combine(date.today(), work_start)
        + timedelta(minutes=settings.late_threshold_minutes)
    ).time()

    local_checkin = check_in_time.astimezone() if check_in_time.tzinfo else check_in_time
    checkin_time = local_checkin.time()
    if checkin_time <= late_cutoff:
        return "Present"
    return "Late"


# ── CSV / Excel Export ────────────────────────────────────────────────────────

def generate_attendance_csv(records: List[dict]) -> bytes:
    """Convert attendance records to a CSV byte string."""
    if not records:
        df = pd.DataFrame(columns=[
            "ID", "Employee Code", "Name", "Department",
            "Date", "Check In", "Check Out", "Status",
            "Confidence Score", "Notes",
        ])
    else:
        df = pd.DataFrame([
            {
                "ID": r.get("id"),
                "Employee Code": r.get("employee_code", ""),
                "Name": r.get("employee_name", ""),
                "Department": r.get("department", ""),
                "Date": r.get("attendance_date", ""),
                "Check In": r.get("check_in", ""),
                "Check Out": r.get("check_out", ""),
                "Status": r.get("status", ""),
                "Confidence Score": f"{r.get('confidence_score', 0):.2f}" if r.get("confidence_score") else "",
                "Notes": r.get("notes", ""),
            }
            for r in records
        ])

    buffer = io.StringIO()
    df.to_csv(buffer, index=False)
    return buffer.getvalue().encode("utf-8")


def generate_attendance_excel(records: List[dict], report_title: str = "Attendance Report") -> bytes:
    """Generate an Excel file from attendance records."""
    buffer = io.BytesIO()

    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        if records:
            df = pd.DataFrame([
                {
                    "Employee Code": r.get("employee_code", ""),
                    "Name": r.get("employee_name", ""),
                    "Department": r.get("department", ""),
                    "Date": r.get("attendance_date", ""),
                    "Check In": r.get("check_in", ""),
                    "Check Out": r.get("check_out", ""),
                    "Status": r.get("status", ""),
                    "Confidence": f"{r.get('confidence_score', 0):.2f}" if r.get("confidence_score") else "",
                    "Notes": r.get("notes", ""),
                }
                for r in records
            ])
        else:
            df = pd.DataFrame()

        df.to_excel(writer, sheet_name="Attendance", index=False)

    return buffer.getvalue()


# ── Validation Helpers ────────────────────────────────────────────────────────

def is_valid_employee_code(code: str) -> bool:
    """Validate employee code format (alphanumeric + hyphens/underscores)."""
    return bool(re.match(r"^[A-Za-z0-9_\-]{2,50}$", code))
```

---

### Step 7: AI Face Recognition Engine
`app/recognition.py` acts as the interface for computer vision logic. It extracts face vectors using the `face_recognition` library (which wraps `dlib`'s ResNet model) and performs face comparison using Euclidean distance metrics.

```python
"""
AI Face Recognition Attendance System
Face Recognition Engine — Encoding, Matching & Camera Capture
"""

import base64
import io
import logging
from pathlib import Path
from typing import List, Optional, Tuple, Dict, Any

import cv2
import numpy as np

from app.config import settings
from app.utils import serialize_encoding, deserialize_encoding, decode_base64_image

logger = logging.getLogger(__name__)


# ── Face Encoding ─────────────────────────────────────────────────────────────

def encode_face_from_path(image_path: str) -> Optional[np.ndarray]:
    """Generate a 128-dimensional face encoding from a saved image file."""
    try:
        import face_recognition as fr
    except ImportError:
        logger.error("face_recognition library not installed.")
        return None

    path = Path(image_path)
    if not path.exists():
        logger.error(f"Image not found: {image_path}")
        return None

    try:
        image = fr.load_image_file(str(path))
        encodings = fr.face_encodings(image)

        if not encodings:
            logger.warning(f"No face detected in image: {image_path}")
            return None

        if len(encodings) > 1:
            logger.warning(
                f"Multiple faces detected in {image_path}. Using the first face."
            )

        return encodings[0]

    except Exception as exc:
        logger.error(f"Error encoding face from {image_path}: {exc}")
        return None


def encode_face_from_array(image_array: np.ndarray) -> Optional[np.ndarray]:
    """Generate a face encoding from a numpy RGB image array."""
    try:
        import face_recognition as fr
    except ImportError:
        logger.error("face_recognition library not installed.")
        return None

    try:
        encodings = fr.face_encodings(image_array)
        if not encodings:
            logger.debug("No face detected in provided image array.")
            return None
        return encodings[0]
    except Exception as exc:
        logger.error(f"Error encoding face from array: {exc}")
        return None


# ── Face Matching ─────────────────────────────────────────────────────────────

def match_face(
    unknown_encoding: np.ndarray,
    known_encodings: List[np.ndarray],
    known_ids: List[int],
    tolerance: float = None,
) -> Tuple[Optional[int], float]:
    """Compare an unknown face encoding against registered face vectors."""
    try:
        import face_recognition as fr
    except ImportError:
        logger.error("face_recognition library not installed.")
        return None, 0.0

    if not known_encodings:
        return None, 0.0

    tol = tolerance or settings.face_tolerance

    # Compute Euclidean distances to all known face templates
    face_distances = fr.face_distance(known_encodings, unknown_encoding)
    best_match_idx = int(np.argmin(face_distances))
    best_distance = float(face_distances[best_match_idx])

    # Convert distance to confidence score (higher is better)
    confidence_score = max(0.0, 1.0 - best_distance)

    if best_distance <= tol:
        matched_id = known_ids[best_match_idx]
        logger.info(
            f"Face matched: employee_id={matched_id}, "
            f"distance={best_distance:.4f}, confidence={confidence_score:.4f}"
        )
        return matched_id, confidence_score
    else:
        logger.info(
            f"No face match found. Best distance={best_distance:.4f} (tolerance={tol})"
        )
        return None, confidence_score


def recognize_from_base64(
    image_base64: str,
    known_encodings: List[np.ndarray],
    known_ids: List[int],
    tolerance: float = None,
) -> Dict[str, Any]:
    """Decode base64 image -> extract face -> match against known faces."""
    result = {
        "success": False,
        "employee_id": None,
        "confidence_score": 0.0,
        "face_detected": False,
        "message": "",
    }

    # Decode image
    try:
        image_array = decode_base64_image(image_base64)
    except Exception as exc:
        result["message"] = f"Image decode failed: {exc}"
        return result

    # Encode face
    unknown_encoding = encode_face_from_array(image_array)
    if unknown_encoding is None:
        result["message"] = "No face detected. Ensure good lighting and a clear frontal view."
        return result

    result["face_detected"] = True

    # Match
    if not known_encodings:
        result["message"] = "No registered employees found in the system."
        return result

    matched_id, confidence = match_face(
        unknown_encoding, known_encodings, known_ids, tolerance
    )
    result["confidence_score"] = confidence

    if matched_id is not None:
        result["success"] = True
        result["employee_id"] = matched_id
        result["message"] = f"Face matched with confidence {confidence:.1%}"
    else:
        result["message"] = (
            f"Face not recognized (confidence: {confidence:.1%})."
        )

    return result


# ── Camera Utilities (Used by Scripts/Tests) ──────────────────────────────────

def capture_face_from_camera(
    camera_index: int = 0,
    display: bool = True,
    save_path: Optional[str] = None,
) -> Optional[np.ndarray]:
    """Capture a single frame from a webcam with face detection overlay."""
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        logger.error(f"Could not open camera at index {camera_index}.")
        return None

    captured_frame = None
    logger.info("Camera opened. Press SPACE to capture, ESC to cancel.")

    # Load Haar cascade detector for overlay frame guidelines
    face_cascade = cv2.CascadeClassifier(
        cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
    )

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                logger.error("Failed to read camera frame.")
                break

            display_frame = frame.copy()

            # Detect faces for visual overlay guidelines
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)

            face_count = len(faces)
            for (x, y, w, h) in faces:
                cv2.rectangle(display_frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

            cv2.putText(
                display_frame,
                f"Faces: {face_count} | SPACE=Capture  ESC=Cancel",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2,
            )

            if display:
                cv2.imshow("Face Capture — AI Attendance System", display_frame)

            key = cv2.waitKey(1) & 0xFF
            if key == 32:  # SPACE bar
                if face_count == 0:
                    logger.warning("No face in frame. Position yourself properly.")
                    continue
                captured_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                logger.info("Frame captured successfully.")
                break
            elif key == 27:  # ESC key
                logger.info("Camera capture cancelled.")
                break

    finally:
        cap.release()
        if display:
            cv2.destroyAllWindows()

    if captured_frame is not None and save_path:
        bgr = cv2.cvtColor(captured_frame, cv2.COLOR_RGB2BGR)
        cv2.imwrite(save_path, bgr)

    return captured_frame


def get_camera_frame_base64(camera_index: int = 0) -> Optional[str]:
    """Capture a single frame from camera and return as a base64 JPEG data URI."""
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        return None

    try:
        # Buffer capture
        for _ in range(5):
            cap.read()
        ret, frame = cap.read()
        if not ret:
            return None

        _, buffer = cv2.imencode(".jpg", frame)
        b64 = base64.b64encode(buffer.tobytes()).decode("utf-8")
        return f"data:image/jpeg;base64,{b64}"
    finally:
        cap.release()


def list_available_cameras(max_index: int = 5) -> List[int]:
    """Return a list of active camera hardware device indices."""
    available = []
    for i in range(max_index):
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            available.append(i)
            cap.release()
    return available
```

---

### Step 8: API Endpoints (FastAPI Routers)

#### 1. Authentication Router (`app/routers/auth.py`)
Exposes security endpoints.

```python
"""
AI Face Recognition Attendance System
Auth Router — Admin Login, Profile, Registration
"""

import logging
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app import models, schemas
from app.auth import (
    authenticate_admin,
    create_access_token,
    get_current_admin,
    get_superadmin,
    hash_password,
)
from app.config import settings
from app.database import get_db

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/login",
    response_model=schemas.TokenResponse,
    summary="Admin login",
)
def admin_login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """Authenticate and obtain a JWT bearer token."""
    admin = authenticate_admin(db, form_data.username, form_data.password)
    if not admin:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        data={"sub": admin.username},
        expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
    )

    return schemas.TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60,
        admin_username=admin.username,
    )


@router.get(
    "/me",
    response_model=schemas.AdminResponse,
    summary="Get current admin profile",
)
def get_me(current_admin: models.Admin = Depends(get_current_admin)):
    """Return the profile data of the logged-in administrator."""
    return current_admin


@router.post(
    "/admins",
    response_model=schemas.AdminResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new admin account",
)
def create_admin(
    admin_data: schemas.AdminCreate,
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_superadmin),
):
    """Create additional admin accounts (requires superadmin token)."""
    # Check duplicate username
    if db.query(models.Admin).filter(
        models.Admin.username == admin_data.username
    ).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Username '{admin_data.username}' is already taken.",
        )

    # Check duplicate email
    if db.query(models.Admin).filter(
        models.Admin.email == admin_data.email
    ).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Email '{admin_data.email}' is already registered.",
        )

    new_admin = models.Admin(
        username=admin_data.username,
        email=admin_data.email,
        hashed_password=hash_password(admin_data.password),
        full_name=admin_data.full_name,
        is_superadmin=admin_data.is_superadmin,
        is_active=True,
    )
    db.add(new_admin)
    db.commit()
    db.refresh(new_admin)

    logger.info(f"New admin created: {new_admin.username}")
    return new_admin
```

---

#### 2. Employee CRUD Router (`app/routers/employee.py`)
Handles employee registration, updates, soft deactivations, hard deletions (cascading images off the disk), and biometric uploads.

```python
"""
AI Face Recognition Attendance System
Employee Router — Registration, CRUD, Face Management
"""

import logging
from typing import List, Optional

from fastapi import (
    APIRouter, Depends, File, Form, HTTPException,
    Query, UploadFile, status
)
from sqlalchemy.orm import Session

from app import models, schemas
from app.auth import get_current_admin
from app.database import get_db
from app.recognition import encode_face_from_path
from app.utils import (
    save_employee_image,
    serialize_encoding,
    is_valid_employee_code,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/employees",
    tags=["Employees"],
)


def get_employee_or_404(employee_id: int, db: Session) -> models.Employee:
    emp = db.query(models.Employee).filter(models.Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee with ID {employee_id} not found.",
        )
    return emp


@router.post(
    "/register",
    response_model=schemas.EmployeeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new employee",
)
async def register_employee(
    employee_code: str = Form(..., description="Unique employee code e.g. EMP001"),
    name: str = Form(..., description="Full name"),
    email: str = Form(..., description="Corporate email address"),
    phone: Optional[str] = Form(None, description="Contact phone number"),
    department: Optional[str] = Form(None, description="Department name"),
    position: Optional[str] = Form(None, description="Job title / position"),
    face_image: Optional[UploadFile] = File(
        None, description="Face image (JPEG/PNG). Upload now or update later."
    ),
    db: Session = Depends(get_db),
    current_admin: models.Admin = Depends(get_current_admin),
):
    """Register employee details and automatically generate biometric face encoding."""
    if not is_valid_employee_code(employee_code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Employee code must be 2-50 alphanumeric characters (hyphens/underscores allowed).",
        )

    # Check duplicates
    if db.query(models.Employee).filter(
        models.Employee.employee_code == employee_code.upper()
    ).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Employee code '{employee_code}' is already registered.",
        )

    if db.query(models.Employee).filter(
        models.Employee.email == email.lower()
    ).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Email '{email}' is already registered.",
        )

    employee = models.Employee(
        employee_code=employee_code.upper(),
        name=name.strip(),
        email=email.lower().strip(),
        phone=phone,
        department=department,
        position=position,
    )
    db.add(employee)
    db.flush()

    if face_image and face_image.filename:
        try:
            image_path = await save_employee_image(face_image, employee.employee_code)
            employee.image_path = image_path

            # Extract 128D encoding vector
            encoding = encode_face_from_path(image_path)
            if encoding is not None:
                employee.face_encoding = serialize_encoding(encoding)
                employee.face_registered = True
                logger.info(f"Face encoding generated for employee: {employee.employee_code}")
            else:
                logger.warning(
                    f"No face detected in image for employee {employee.employee_code}."
                )
        except HTTPException:
            db.rollback()
            raise
        except Exception as exc:
            db.rollback()
            logger.error(f"Face processing error: {exc}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Employee created but face processing failed. Update face image later.",
            )

    db.commit()
    db.refresh(employee)
    return employee


@router.get(
    "/",
    response_model=schemas.EmployeeListResponse,
    summary="List all employees",
)
def list_employees(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    department: Optional[str] = Query(None),
    is_active: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    """Retrieve filtered, paginated employee records."""
    query = db.query(models.Employee)

    if department:
        query = query.filter(models.Employee.department.ilike(f"%{department}%"))
    if is_active is not None:
        query = query.filter(models.Employee.is_active == is_active)
    if search:
        term = f"%{search}%"
        query = query.filter(
            models.Employee.name.ilike(term)
            | models.Employee.email.ilike(term)
            | models.Employee.employee_code.ilike(term)
        )

    total = query.count()
    employees = query.offset(skip).limit(limit).all()

    return {"total": total, "employees": employees}


@router.get(
    "/{employee_id}",
    response_model=schemas.EmployeeResponse,
    summary="Get employee by ID",
)
def get_employee(
    employee_id: int,
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    return get_employee_or_404(employee_id, db)


@router.put(
    "/{employee_id}",
    response_model=schemas.EmployeeResponse,
    summary="Update employee information",
)
def update_employee(
    employee_id: int,
    update_data: schemas.EmployeeUpdate,
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    """Update textual attributes of an employee profile."""
    employee = get_employee_or_404(employee_id, db)
    update_dict = update_data.model_dump(exclude_unset=True)

    # Validate email uniqueness on modify
    if "email" in update_dict and update_dict["email"] != employee.email:
        if db.query(models.Employee).filter(
            models.Employee.email == update_dict["email"].lower(),
            models.Employee.id != employee_id,
        ).first():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Email '{update_dict['email']}' is already in use.",
            )
        update_dict["email"] = update_dict["email"].lower()

    for field, value in update_dict.items():
        setattr(employee, field, value)

    db.commit()
    db.refresh(employee)
    return employee


@router.delete(
    "/{employee_id}",
    response_model=schemas.MessageResponse,
    summary="Deactivate an employee",
)
def deactivate_employee(
    employee_id: int,
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    """Soft delete an employee (preserves logs for reporting)."""
    employee = get_employee_or_404(employee_id, db)
    employee.is_active = False
    db.commit()
    return {
        "success": True,
        "message": f"Employee '{employee.name}' has been deactivated.",
    }


@router.delete(
    "/{employee_id}/hard",
    response_model=schemas.MessageResponse,
    summary="Permanently delete an employee",
)
def hard_delete_employee(
    employee_id: int,
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    """Hard delete an employee (removes all database records and images from disk)."""
    import os
    employee = get_employee_or_404(employee_id, db)
    
    name = employee.name
    code = employee.employee_code
    
    if employee.image_path and os.path.exists(employee.image_path):
        try:
            os.remove(employee.image_path)
        except Exception as e:
            logger.error(f"Failed to delete face image file: {e}")

    db.delete(employee)
    db.commit()
    return {
        "success": True,
        "message": f"Employee '{name}' ({code}) has been permanently deleted.",
    }


@router.post(
    "/{employee_id}/update-face",
    response_model=schemas.FaceRegistrationResponse,
    summary="Update employee face image",
)
async def update_employee_face(
    employee_id: int,
    face_image: UploadFile = File(..., description="New face image"),
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    """Register a new face image and update the 128D biometric vector."""
    employee = get_employee_or_404(employee_id, db)

    image_path = await save_employee_image(face_image, employee.employee_code)

    encoding = encode_face_from_path(image_path)
    if encoding is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No face detected. Use a clear, frontal face photo.",
        )

    employee.image_path = image_path
    employee.face_encoding = serialize_encoding(encoding)
    employee.face_registered = True
    db.commit()

    return {
        "success": True,
        "employee_id": employee.id,
        "employee_name": employee.name,
        "message": "Face image updated and encoding regenerated successfully.",
    }


@router.get(
    "/by-code/{employee_code}",
    response_model=schemas.EmployeeResponse,
    summary="Get employee by code",
)
def get_employee_by_code(
    employee_code: str,
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    employee = db.query(models.Employee).filter(
        models.Employee.employee_code == employee_code.upper()
    ).first()
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee with code '{employee_code}' not found.",
        )
    return employee
```

---

#### 3. Attendance Tracking & Reporting Router (`app/routers/attendance.py`)
Processes biometrics camera submissions. Marks check-in (first scan of the day) and check-out (subsequent scan of the day) automatically. Handles reports, individual analytics breakdowns, manual log overrides, and file downloads.

```python
"""
AI Face Recognition Attendance System
Attendance Router — Mark, Check-out, Reports, Analytics, Export
"""

import logging
from datetime import date, datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import and_
from sqlalchemy.orm import Session, joinedload

from app import models, schemas
from app.auth import get_current_admin
from app.database import get_db
from app.recognition import recognize_from_base64
from app.utils import (
    compute_attendance_status,
    deserialize_encoding,
    generate_attendance_csv,
    generate_attendance_excel,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/attendance",
    tags=["Attendance"],
)


def _load_known_encodings(db: Session):
    """Load active, registered face templates from DB."""
    employees = (
        db.query(models.Employee)
        .filter(
            models.Employee.is_active == True,
            models.Employee.face_registered == True,
            models.Employee.face_encoding.isnot(None),
        )
        .all()
    )

    known_encodings = []
    known_ids = []
    for emp in employees:
        try:
            enc = deserialize_encoding(emp.face_encoding)
            known_encodings.append(enc)
            known_ids.append(emp.id)
        except Exception as exc:
            logger.warning(f"Failed to deserialize encoding for employee {emp.id}: {exc}")

    return known_encodings, known_ids


def _attendance_to_dict(record: models.Attendance) -> dict:
    return {
        "id": record.id,
        "employee_id": record.employee_id,
        "employee_code": record.employee.employee_code if record.employee else "",
        "employee_name": record.employee.name if record.employee else "",
        "department": record.employee.department if record.employee else "",
        "attendance_date": str(record.attendance_date),
        "check_in": str(record.check_in) if record.check_in else "",
        "check_out": str(record.check_out) if record.check_out else "",
        "status": record.status.value if hasattr(record.status, "value") else record.status,
        "confidence_score": record.confidence_score,
        "notes": record.notes or "",
    }


def _build_attendance_response(record: models.Attendance) -> schemas.AttendanceResponse:
    return schemas.AttendanceResponse(
        id=record.id,
        employee_id=record.employee_id,
        employee_name=record.employee.name if record.employee else "Unknown",
        employee_code=record.employee.employee_code if record.employee else "",
        department=record.employee.department if record.employee else None,
        check_in=record.check_in,
        check_out=record.check_out,
        attendance_date=record.attendance_date,
        status=record.status.value if hasattr(record.status, "value") else record.status,
        confidence_score=record.confidence_score,
        notes=record.notes,
    )


@router.post(
    "/mark",
    response_model=schemas.AttendanceMarkResponse,
    summary="Mark attendance via face recognition",
)
def mark_attendance(
    request: schemas.AttendanceMarkRequest,
    db: Session = Depends(get_db),
):
    """
    Kiosk endpoint to mark attendance via face match.
    - First scan of date -> Check-In
    - Second scan of date -> Check-Out
    """
    today = date.today()
    now = datetime.now()

    known_encodings, known_ids = _load_known_encodings(db)

    if not known_encodings:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No registered employee faces found. Please register employees first.",
        )

    # Face matcher execution
    recognition_result = recognize_from_base64(
        request.image_base64, known_encodings, known_ids
    )

    if not recognition_result["face_detected"]:
        return schemas.AttendanceMarkResponse(
            success=False,
            message=recognition_result["message"],
        )

    if not recognition_result["success"]:
        return schemas.AttendanceMarkResponse(
            success=False,
            message=recognition_result["message"],
            confidence_score=recognition_result.get("confidence_score"),
        )

    employee_id = recognition_result["employee_id"]
    confidence_score = recognition_result["confidence_score"]

    employee = db.query(models.Employee).filter(
        models.Employee.id == employee_id,
        models.Employee.is_active == True,
    ).first()

    if not employee:
        return schemas.AttendanceMarkResponse(
            success=False,
            message="Recognized employee account is no longer active.",
        )

    existing = db.query(models.Attendance).filter(
        and_(
            models.Attendance.employee_id == employee_id,
            models.Attendance.attendance_date == today,
        )
    ).first()

    if existing is None:
        # Check-in
        attendance_status = compute_attendance_status(now)
        new_record = models.Attendance(
            employee_id=employee_id,
            check_in=now,
            attendance_date=today,
            status=models.AttendanceStatus(attendance_status),
            confidence_score=confidence_score,
        )
        db.add(new_record)
        db.commit()
        db.refresh(new_record)

        return schemas.AttendanceMarkResponse(
            success=True,
            message=f"Check-In successful! Welcome, {employee.name.split()[0]}!",
            employee_id=employee.id,
            employee_name=employee.name,
            employee_code=employee.employee_code,
            action="check_in",
            timestamp=now,
            confidence_score=confidence_score,
            status=attendance_status,
        )

    elif existing.check_out is None:
        # Check-out
        existing.check_out = now
        db.commit()

        duration = now - existing.check_in
        hours, remainder = divmod(int(duration.total_seconds()), 3600)
        minutes = remainder // 60

        return schemas.AttendanceMarkResponse(
            success=True,
            message=(
                f"Check-Out successful! Goodbye, {employee.name.split()[0]}! "
                f"Worked: {hours}h {minutes}m."
            ),
            employee_id=employee.id,
            employee_name=employee.name,
            employee_code=employee.employee_code,
            action="check_out",
            timestamp=now,
            confidence_score=confidence_score,
            status=existing.status.value if hasattr(existing.status, "value") else existing.status,
        )

    else:
        # Already checked out today
        return schemas.AttendanceMarkResponse(
            success=False,
            message=(
                f"{employee.name} has already completed attendance for today "
                f"(In: {existing.check_in.strftime('%H:%M')}, Out: {existing.check_out.strftime('%H:%M')})."
            ),
            employee_id=employee.id,
            employee_name=employee.name,
            employee_code=employee.employee_code,
            action="already_done",
            confidence_score=confidence_score,
        )


@router.post(
    "/checkout/{employee_id}",
    response_model=schemas.AttendanceCheckoutResponse,
    summary="Manual check-out for an employee",
)
def manual_checkout(
    employee_id: int,
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    """Admin override to checkout an employee."""
    today = date.today()
    now = datetime.now()

    record = db.query(models.Attendance).filter(
        and_(
            models.Attendance.employee_id == employee_id,
            models.Attendance.attendance_date == today,
        )
    ).first()

    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No check-in record found for employee {employee_id} today.",
        )

    if record.check_out is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Employee has already checked out today.",
        )

    record.check_out = now
    db.commit()

    return schemas.AttendanceCheckoutResponse(
        success=True,
        message="Manual check-out recorded successfully.",
        employee_id=employee_id,
        check_out=now,
    )


@router.get(
    "/today",
    response_model=schemas.AttendanceReportResponse,
    summary="Get today's attendance summary",
)
def get_today_attendance(
    department: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    """Return dashboard attendance metric summary for today."""
    today = date.today()

    query = (
        db.query(models.Attendance)
        .options(joinedload(models.Attendance.employee))
        .filter(models.Attendance.attendance_date == today)
    )

    if department:
        query = query.join(models.Employee).filter(
            models.Employee.department.ilike(f"%{department}%")
        )

    records = query.all()

    emp_query = db.query(models.Employee).filter(models.Employee.is_active == True)
    if department:
        emp_query = emp_query.filter(
            models.Employee.department.ilike(f"%{department}%")
        )
    total_employees = emp_query.count()

    present = sum(1 for r in records if r.status == models.AttendanceStatus.PRESENT)
    late = sum(1 for r in records if r.status == models.AttendanceStatus.LATE)
    absent = total_employees - len(records)
    rate = round((len(records) / total_employees * 100) if total_employees > 0 else 0.0, 2)

    summary = schemas.DailyAttendanceSummary(
        attendance_date=today,
        total_employees=total_employees,
        present=present,
        late=late,
        absent=absent,
        attendance_rate=rate,
    )

    return schemas.AttendanceReportResponse(
        summary=summary,
        records=[_build_attendance_response(r) for r in records],
    )


@router.get(
    "/report",
    response_model=schemas.AttendanceReportResponse,
    summary="Get attendance report by date range",
)
def get_attendance_report(
    start_date: date = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: date = Query(..., description="End date (YYYY-MM-DD)"),
    employee_id: Optional[int] = Query(None),
    department: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    """Fetch attendance list report across dates with parameters."""
    if start_date > end_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="start_date must be on or before end_date.",
        )
    if (end_date - start_date).days > 365:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Date range cannot exceed 365 days.",
        )

    query = (
        db.query(models.Attendance)
        .options(joinedload(models.Attendance.employee))
        .filter(
            and_(
                models.Attendance.attendance_date >= start_date,
                models.Attendance.attendance_date <= end_date,
            )
        )
    )

    if employee_id:
        query = query.filter(models.Attendance.employee_id == employee_id)
    if department:
        query = query.join(models.Employee).filter(
            models.Employee.department.ilike(f"%{department}%")
        )
    if status_filter:
        query = query.filter(models.Attendance.status == status_filter)

    records = query.order_by(
        models.Attendance.attendance_date.desc(),
        models.Attendance.check_in.desc(),
    ).all()

    total_employees = db.query(models.Employee).filter(
        models.Employee.is_active == True
    ).count()
    working_days = (end_date - start_date).days + 1

    present = sum(1 for r in records if r.status == models.AttendanceStatus.PRESENT)
    late = sum(1 for r in records if r.status == models.AttendanceStatus.LATE)

    summary = schemas.DailyAttendanceSummary(
        attendance_date=end_date,
        total_employees=total_employees,
        present=present,
        late=late,
        absent=max(0, total_employees * working_days - len(records)),
        attendance_rate=round(
            (len(records) / (total_employees * working_days) * 100)
            if total_employees > 0 else 0.0,
            2,
        ),
    )

    return schemas.AttendanceReportResponse(
        summary=summary,
        records=[_build_attendance_response(r) for r in records],
    )


@router.get(
    "/employee/{employee_id}",
    response_model=List[schemas.AttendanceResponse],
    summary="Get attendance history for a specific employee",
)
def get_employee_attendance(
    employee_id: int,
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    since = date.today() - timedelta(days=days)

    records = (
        db.query(models.Attendance)
        .options(joinedload(models.Attendance.employee))
        .filter(
            and_(
                models.Attendance.employee_id == employee_id,
                models.Attendance.attendance_date >= since,
            )
        )
        .order_by(models.Attendance.attendance_date.desc())
        .all()
    )

    return [_build_attendance_response(r) for r in records]


@router.post(
    "/manual",
    response_model=schemas.MessageResponse,
    summary="Log or edit attendance manually",
)
def manual_log_attendance(
    log_data: schemas.AttendanceManualLog,
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    """Create, edit, or delete a day's logs (deletes if check_in & check_out are null)."""
    employee = db.query(models.Employee).filter(
        models.Employee.id == log_data.employee_id
    ).first()
    
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee with ID {log_data.employee_id} not found."
        )

    record = db.query(models.Attendance).filter(
        and_(
            models.Attendance.employee_id == log_data.employee_id,
            models.Attendance.attendance_date == log_data.attendance_date,
        )
    ).first()

    # Clear/Delete record if timestamps are omitted
    if log_data.check_in is None and log_data.check_out is None:
        if record:
            db.delete(record)
            db.commit()
            return {
                "success": True,
                "message": f"Attendance record for {employee.name} has been cleared.",
            }
        else:
            return {
                "success": True,
                "message": "No attendance record existed for the specified date.",
            }

    if log_data.status:
        attendance_status = log_data.status
    elif log_data.check_in:
        attendance_status = compute_attendance_status(log_data.check_in)
    else:
        attendance_status = models.AttendanceStatus.PRESENT

    if record:
        record.check_in = log_data.check_in
        record.check_out = log_data.check_out
        record.status = models.AttendanceStatus(attendance_status)
        if log_data.notes is not None:
            record.notes = log_data.notes
    else:
        record = models.Attendance(
            employee_id=log_data.employee_id,
            attendance_date=log_data.attendance_date,
            check_in=log_data.check_in,
            check_out=log_data.check_out,
            status=models.AttendanceStatus(attendance_status),
            notes=log_data.notes,
            confidence_score=1.0,
        )
        db.add(record)

    db.commit()
    return {
        "success": True,
        "message": f"Attendance record for {employee.name} updated successfully.",
    }


@router.get(
    "/employee/{employee_id}/analytics",
    response_model=schemas.EmployeeDetailAnalyticsResponse,
    summary="Get monthly and yearly analytics for an individual employee",
)
def get_individual_employee_analytics(
    employee_id: int,
    year: int = Query(..., ge=2020, le=2100),
    month: int = Query(..., ge=1, le=12),
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    """Retrieve detailed yearly, monthly aggregated and raw logs for an individual."""
    from calendar import monthrange
    
    employee = db.query(models.Employee).filter(models.Employee.id == employee_id).first()
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee with ID {employee_id} not found."
        )

    today = date.today()
    start_of_year = date(year, 1, 1)
    end_of_year = date(year, 12, 31)
    
    yearly_records = db.query(models.Attendance).filter(
        and_(
            models.Attendance.employee_id == employee_id,
            models.Attendance.attendance_date >= start_of_year,
            models.Attendance.attendance_date <= end_of_year,
        )
    ).all()
    
    records_by_month = {m: [] for m in range(1, 13)}
    for r in yearly_records:
        r_month = r.attendance_date.month
        records_by_month[r_month].append(r)
        
    monthly_breakdown = []
    
    total_yearly_expected = 0
    total_yearly_present = 0
    total_yearly_late = 0
    total_yearly_absent = 0
    
    for m in range(1, 13):
        m_records = records_by_month[m]
        
        if year < today.year:
            _, days_in_month = monthrange(year, m)
            expected_days = days_in_month
        elif year == today.year:
            if m < today.month:
                _, days_in_month = monthrange(year, m)
                expected_days = days_in_month
            elif m == today.month:
                expected_days = today.day
            else:
                expected_days = 0
        else:
            expected_days = 0
            
        present_count = sum(1 for r in m_records if r.status == models.AttendanceStatus.PRESENT)
        late_count = sum(1 for r in m_records if r.status == models.AttendanceStatus.LATE)
        total_marked = len(m_records)
        absent_count = max(0, expected_days - total_marked) if expected_days > 0 else 0
        
        pct = round((total_marked / expected_days * 100), 2) if expected_days > 0 else 0.0
        
        monthly_breakdown.append(
            schemas.EmployeeMonthlyBreakdownItem(
                month=m,
                present_days=present_count,
                late_days=late_count,
                absent_days=absent_count,
                attendance_percentage=pct if expected_days > 0 else 100.0 if total_marked > 0 else 0.0
            )
        )
        
        total_yearly_expected += expected_days
        total_yearly_present += present_count
        total_yearly_late += late_count
        total_yearly_absent += absent_count
        
    yearly_pct = round(((total_yearly_present + total_yearly_late) / total_yearly_expected * 100), 2) if total_yearly_expected > 0 else 0.0
    
    yearly_stats = schemas.EmployeeYearlyStats(
        year=year,
        total_expected_days=total_yearly_expected,
        present_days=total_yearly_present,
        late_days=total_yearly_late,
        absent_days=total_yearly_absent,
        attendance_percentage=yearly_pct if total_yearly_expected > 0 else 100.0 if (total_yearly_present + total_yearly_late) > 0 else 0.0
    )
    
    target_records = records_by_month[month]
    target_records.sort(key=lambda x: x.attendance_date, reverse=True)
    
    return schemas.EmployeeDetailAnalyticsResponse(
        yearly_stats=yearly_stats,
        monthly_breakdown=monthly_breakdown,
        monthly_records=[_build_attendance_response(r) for r in target_records]
    )


@router.get(
    "/analytics",
    response_model=schemas.MonthlyAnalyticsResponse,
    summary="Monthly attendance analytics",
)
def get_monthly_analytics(
    month: int = Query(..., ge=1, le=12),
    year: int = Query(..., ge=2020, le=2100),
    department: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    """Retrieve monthly statistics comparing metrics across all employees."""
    from calendar import monthrange

    _, days_in_month = monthrange(year, month)
    start_date = date(year, month, 1)
    end_date = date(year, month, days_in_month)

    emp_query = db.query(models.Employee).filter(models.Employee.is_active == True)
    if department:
        emp_query = emp_query.filter(
            models.Employee.department.ilike(f"%{department}%")
        )
    employees = emp_query.all()

    analytics = []
    for emp in employees:
        records = (
            db.query(models.Attendance)
            .filter(
                and_(
                    models.Attendance.employee_id == emp.id,
                    models.Attendance.attendance_date >= start_date,
                    models.Attendance.attendance_date <= end_date,
                )
            )
            .all()
        )

        present_days = sum(1 for r in records if r.status == models.AttendanceStatus.PRESENT)
        late_days = sum(1 for r in records if r.status == models.AttendanceStatus.LATE)
        total_marked = len(records)
        absent_days = days_in_month - total_marked
        attendance_pct = round((total_marked / days_in_month * 100), 2)

        analytics.append(
            schemas.MonthlyAnalyticsItem(
                employee_id=emp.id,
                employee_name=emp.name,
                employee_code=emp.employee_code,
                department=emp.department,
                total_days=days_in_month,
                present_days=present_count if 'present_count' in locals() else present_days,
                late_days=late_days,
                absent_days=absent_days,
                attendance_percentage=attendance_pct,
            )
        )

    analytics.sort(key=lambda x: x.attendance_percentage, reverse=True)

    return schemas.MonthlyAnalyticsResponse(
        month=month,
        year=year,
        working_days=days_in_month,
        analytics=analytics,
    )


@router.get(
    "/export-csv",
    summary="Export attendance report as CSV",
    response_class=Response,
)
def export_csv(
    start_date: date = Query(...),
    end_date: date = Query(...),
    employee_id: Optional[int] = Query(None),
    department: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    query = (
        db.query(models.Attendance)
        .options(joinedload(models.Attendance.employee))
        .filter(
            and_(
                models.Attendance.attendance_date >= start_date,
                models.Attendance.attendance_date <= end_date,
            )
        )
    )
    if employee_id:
        query = query.filter(models.Attendance.employee_id == employee_id)
    if department:
        query = query.join(models.Employee).filter(
            models.Employee.department.ilike(f"%{department}%")
        )

    records = query.order_by(
        models.Attendance.attendance_date.desc(),
        models.Attendance.check_in.desc(),
    ).all()

    csv_bytes = generate_attendance_csv([_attendance_to_dict(r) for r in records])

    filename = f"attendance_{start_date}_{end_date}.csv"
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get(
    "/export-excel",
    summary="Export attendance report as Excel",
    response_class=Response,
)
def export_excel(
    start_date: date = Query(...),
    end_date: date = Query(...),
    employee_id: Optional[int] = Query(None),
    department: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    query = (
        db.query(models.Attendance)
        .options(joinedload(models.Attendance.employee))
        .filter(
            and_(
                models.Attendance.attendance_date >= start_date,
                models.Attendance.attendance_date <= end_date,
            )
        )
    )
    if employee_id:
        query = query.filter(models.Attendance.employee_id == employee_id)
    if department:
        query = query.join(models.Employee).filter(
            models.Employee.department.ilike(f"%{department}%")
        )

    records = query.order_by(models.Attendance.attendance_date.desc()).all()

    excel_bytes = generate_attendance_excel(
        [_attendance_to_dict(r) for r in records],
        report_title=f"Attendance {start_date} to {end_date}",
    )

    filename = f"attendance_{start_date}_{end_date}.xlsx"
    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
```

---

### Step 9: App Initialization & Middleware Setup
`app/main.py` bootstraps the FastAPI framework, runs initial database connection checks, verifies table configurations, and sets up GZip compression and CORS headers.

```python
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
    """Manage application startup and shutdown events."""
    logger.info("=" * 60)
    logger.info("  AI Face Recognition Attendance System")
    logger.info(f"  Version : {settings.app_version}")
    logger.info("=" * 60)

    # 1. Verify DB connectivity
    if not check_db_connection():
        logger.critical(
            "Cannot connect to MySQL. Verify status & credentials."
        )

    # 2. Create tables
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("[OK] Database tables verified.")
    except Exception as exc:
        logger.error(f"[ERROR] Table creation failed: {exc}")

    # 3. Seed default admin credentials
    try:
        db = SessionLocal()
        seed_default_admin(db)
        db.close()
    except Exception as exc:
        logger.error(f"Admin seed failed: {exc}")

    # 4. Ensure directories exist
    ensure_directories()

    yield

    logger.info("[SHUTDOWN] Shutting down AI Attendance System...")


# ── App Factory ───────────────────────────────────────────────────────────────
app = FastAPI(
    title="AI Face Recognition Attendance System",
    description="Production-ready attendance using real-time facial recognition.",
    version=settings.app_version,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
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
    """Log every request timing metrics."""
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


@app.get("/health", tags=["Health"], summary="Database & system health check")
def health_check():
    """Verify database connection status."""
    db_ok = check_db_connection()
    return {
        "status": "healthy" if db_ok else "degraded",
        "version": settings.app_version,
        "database": "connected" if db_ok else "disconnected",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
```

---

### Step 10: Helper Shell Scripts

#### 1. Camera Testing (`scripts/camera_test.py`)
Assists in checking camera hardware frames and debugging connections outside browser boundaries.

```python
"""
AI Face Recognition Attendance System
Camera Test & Attendance Marking Utility Script
"""

import sys
import os
import argparse
import base64

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def list_cameras():
    try:
        from app.recognition import list_available_cameras
        cameras = list_available_cameras()
        if cameras:
            print(f"✅ Available cameras: {cameras}")
        else:
            print("❌ No cameras found.")
        return cameras
    except Exception as e:
        print(f"Error listing cameras: {e}")
        return []


def capture_and_encode(camera_index: int = 0, save_path: str = None):
    try:
        from app.recognition import capture_face_from_camera
        import cv2

        frame = capture_face_from_camera(
            camera_index=camera_index,
            display=True,
            save_path=save_path,
        )

        if frame is None:
            print("❌ No frame captured.")
            return None

        img_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        _, buffer = cv2.imencode(".jpg", img_bgr)
        b64 = base64.b64encode(buffer.tobytes()).decode("utf-8")
        return f"data:image/jpeg;base64,{b64}"

    except Exception as e:
        print(f"Error capturing image: {e}")
        return None


def mark_attendance_via_api(base_url: str = "http://127.0.0.1:8000", camera_index: int = 0):
    try:
        import requests

        print(f"📸 Capturing from camera {camera_index}...")
        image_b64 = capture_and_encode(camera_index)
        if not image_b64:
            return

        print("🤖 Sending to face recognition API...")
        response = requests.post(
            f"{base_url}/attendance/mark",
            json={"image_base64": image_b64},
            timeout=30,
        )

        result = response.json()
        print("\n" + "=" * 50)
        if result.get("success"):
            print(f"✅ {result['message']}")
            print(f"   Employee : {result.get('employee_name')}")
            print(f"   Code     : {result.get('employee_code')}")
            print(f"   Action   : {result.get('action')}")
            print(f"   Confidence: {result.get('confidence_score', 0):.1%}")
        else:
            print(f"❌ {result.get('message', 'Unknown error')}")
        print("=" * 50)

    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to API. Ensure backend is running.")
    except Exception as e:
        print(f"Error: {e}")


def main():
    parser = argparse.ArgumentParser(description="Biometric Kiosk Testing Utility")
    parser.add_argument("--mode", choices=["list", "capture", "mark"], default="list")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--save", type=str, default=None)
    parser.add_argument("--url", type=str, default="http://127.0.0.1:8000")

    args = parser.parse_args()

    if args.mode == "list":
        list_cameras()
    elif args.mode == "capture":
        save_path = args.save or f"captured_frame_cam{args.camera}.jpg"
        b64 = capture_and_encode(args.camera, save_path=save_path)
        if b64:
            print(f"✅ Frame saved to: {save_path}")
    elif args.mode == "mark":
        mark_attendance_via_api(args.url, args.camera)


if __name__ == "__main__":
    main()
```

#### 2. DB Seeder (`scripts/db_seed.py`)
Creates system tables and resets relational schemas for clean deployment initializations.

```python
"""
AI Face Recognition Attendance System
Admin Seeding / Database Management Script
"""

import sys
import os
import argparse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def seed():
    from app.database import engine, SessionLocal, check_db_connection, Base
    from app.auth import seed_default_admin
    import app.models

    print("\n🗄️  AI Attendance System — Database Setup")
    print("-" * 45)

    if not check_db_connection():
        print("❌ Cannot connect to database. Check your .env config.")
        sys.exit(1)

    # Re-verify and create tables
    Base.metadata.create_all(bind=engine)
    print("✅ All tables created.")

    db = SessionLocal()
    try:
        seed_default_admin(db)
        print("✅ Default admin seeded.")
    finally:
        db.close()


def reset():
    from app.database import engine, Base
    import app.models

    confirm = input(
        "\n⚠️  WARNING: This will DROP ALL TABLES and delete all data.\n"
        "Type 'yes' to confirm: "
    )
    if confirm.strip().lower() != "yes":
        print("❌ Reset cancelled.")
        return

    print("🗑️  Dropping all tables...")
    Base.metadata.drop_all(bind=engine)
    print("✅ Tables dropped.")

    print("🔨 Recreating tables...")
    Base.metadata.create_all(bind=engine)
    seed()


def main():
    parser = argparse.ArgumentParser(description="Database setup management")
    parser.add_argument("--reset", action="store_true", help="Drop and rebuild schemas")
    args = parser.parse_args()

    if args.reset:
        reset()
    else:
        seed()


if __name__ == "__main__":
    main()
```

#### 3. Database Init script (`init.sql`)
Creates database namespaces automatically when initializing a Docker orchestration container.

```sql
CREATE DATABASE IF NOT EXISTS attendance_system
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE attendance_system;
```

---

### Step 11: Single-Page Application (SPA) Frontend

#### 1. Layout View (`static/index.html`)
The HTML structures screens for logins, analytics, employee list CRUDs, camera scan cards, and log override modals.

```html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>AI Face Recognition Attendance System</title>
  <meta name="description" content="AI-powered attendance management using real-time facial recognition." />

  <!-- Fonts & Icons -->
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.0/css/all.min.css" />

  <!-- App CSS -->
  <link rel="stylesheet" href="/static/css/app.css" />
</head>
<body>

<!-- TOAST CONTAINER -->
<div id="toast-container"></div>

<!-- LOGIN PAGE -->
<div id="login-page">
  <div class="login-card">
    <div class="login-logo">
      <div class="logo-icon">🤖</div>
      <div class="logo-text">
        <h2>AI Attendance</h2>
        <span>Face Recognition System</span>
      </div>
    </div>

    <h1>Welcome back</h1>
    <p>Sign in to your admin dashboard</p>

    <form id="login-form" autocomplete="off">
      <div class="form-group">
        <label class="form-label" for="login-username">Username</label>
        <div class="input-icon-wrap">
          <i class="fas fa-user icon"></i>
          <input id="login-username" type="text" class="form-control" placeholder="Enter username" value="admin" required />
        </div>
      </div>

      <div class="form-group">
        <label class="form-label" for="login-password">Password</label>
        <div class="input-icon-wrap">
          <i class="fas fa-lock icon"></i>
          <input id="login-password" type="password" class="form-control" placeholder="Enter password" value="admin123" required />
        </div>
      </div>

      <p id="login-error" style="color:var(--danger);font-size:13px;margin-bottom:12px;"></p>

      <button id="login-btn" type="submit" class="btn btn-primary btn-full btn-lg">
        <div class="spinner"></div>
        <span class="btn-text"><i class="fas fa-sign-in-alt"></i> &nbsp;Sign In</span>
      </button>
    </form>

    <div class="divider"></div>
    <p class="text-xs text-muted" style="text-align:center">
      Default: <strong style="color:var(--text-secondary)">admin</strong> /
      <strong style="color:var(--text-secondary)">admin123</strong>
    </p>
  </div>
</div>

<!-- APP SHELL -->
<div id="app-shell">

  <!-- Sidebar -->
  <aside class="sidebar">
    <div class="sidebar-header">
      <div class="sidebar-brand">
        <div class="brand-icon">🤖</div>
        <div>
          <div class="brand-name">AI Attendance</div>
          <div class="brand-sub">Face Recognition</div>
        </div>
      </div>
    </div>

    <nav class="sidebar-nav">
      <div class="nav-section-label">Main</div>

      <div class="nav-item active" data-page="dashboard">
        <i class="fas fa-chart-pie nav-icon"></i>
        <span>Dashboard</span>
      </div>

      <div class="nav-item" data-page="employees">
        <i class="fas fa-users nav-icon"></i>
        <span>Employees</span>
      </div>

      <div class="nav-item" data-page="scan">
        <i class="fas fa-camera nav-icon"></i>
        <span>Live Scan</span>
      </div>

      <div class="nav-section-label" style="margin-top:12px">Reports</div>

      <div class="nav-item" data-page="reports">
        <i class="fas fa-file-alt nav-icon"></i>
        <span>Attendance Report</span>
      </div>

      <div class="nav-section-label" style="margin-top:12px">System</div>

      <a class="nav-item" href="/docs" target="_blank">
        <i class="fas fa-code nav-icon"></i>
        <span>Swagger API</span>
      </a>
    </nav>

    <div class="sidebar-footer">
      <div class="user-card" id="btn-logout" title="Click to logout">
        <div class="user-avatar" id="sidebar-user-initial">A</div>
        <div class="user-info">
          <div class="user-name" id="sidebar-username">admin</div>
          <div class="user-role">Administrator</div>
        </div>
        <i class="fas fa-sign-out-alt" style="color:var(--text-muted);font-size:14px"></i>
      </div>
    </div>
  </aside>

  <!-- Main Wrap -->
  <div class="main-wrap">

    <header class="top-header">
      <div class="page-title">
        <h1 id="page-heading">Dashboard</h1>
        <p id="page-subheading">Overview &amp; today's attendance</p>
      </div>
      <div class="header-actions">
        <div class="status-badge">
          <div class="status-dot"></div>
          System Online
        </div>
        <span class="text-sm text-muted">
          <i class="fas fa-user-shield" style="color:var(--primary)"></i>
          &nbsp;<span id="header-username">admin</span>
        </span>
      </div>
    </header>

    <div class="page-content">

      <!-- DASHBOARD PAGE -->
      <div id="page-dashboard" class="page active">
        <!-- Stats Grid -->
        <div class="stats-grid">
          <div class="stat-card indigo">
            <div class="stat-icon"><i class="fas fa-users"></i></div>
            <div class="stat-value" id="stat-employees">—</div>
            <div class="stat-label">Total Employees</div>
          </div>
          <div class="stat-card cyan">
            <div class="stat-icon"><i class="fas fa-user-check"></i></div>
            <div class="stat-value" id="stat-present">—</div>
            <div class="stat-label">Present Today</div>
          </div>
          <div class="stat-card amber">
            <div class="stat-icon"><i class="fas fa-clock"></i></div>
            <div class="stat-value" id="stat-late">—</div>
            <div class="stat-label">Late Today</div>
          </div>
          <div class="stat-card red">
            <div class="stat-icon"><i class="fas fa-user-times"></i></div>
            <div class="stat-value" id="stat-absent">—</div>
            <div class="stat-label">Absent Today</div>
          </div>
          <div class="stat-card green">
            <div class="stat-icon"><i class="fas fa-percent"></i></div>
            <div class="stat-value" id="stat-rate">—</div>
            <div class="stat-label">Attendance Rate</div>
          </div>
        </div>

        <div style="display:grid;grid-template-columns:1fr 280px;gap:20px;align-items:start">
          <!-- Today's Table -->
          <div class="card">
            <div class="card-header">
              <div>
                <div class="card-title">Today's Attendance</div>
                <div class="card-subtitle" id="today-date"></div>
              </div>
              <div class="flex gap-2">
                <button class="btn btn-ghost btn-sm" onclick="Pages.dashboard.load()">
                  <i class="fas fa-sync-alt"></i> Refresh
                </button>
                <button class="btn btn-primary btn-sm" onclick="Router.navigate('scan')">
                  <i class="fas fa-camera"></i> Scan
                </button>
              </div>
            </div>
            <div class="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Employee</th>
                    <th>Department</th>
                    <th>Check In</th>
                    <th>Check Out</th>
                    <th>Status</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody id="today-tbody">
                  <tr><td colspan="6"><div class="table-loader"><div class="spinner"></div> Loading...</div></td></tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- Pie Breakdown -->
          <div class="card">
            <div class="card-header">
              <div class="card-title">Today's Breakdown</div>
            </div>
            <div style="position:relative;height:200px;display:flex;align-items:center;justify-content:center">
              <canvas id="donut-chart"></canvas>
            </div>
            <div style="display:flex;flex-direction:column;gap:8px;margin-top:16px">
              <div class="flex items-center justify-between">
                <div class="flex items-center gap-2"><div style="width:10px;height:10px;background:#10b981;border-radius:2px"></div><span class="text-sm">Present</span></div>
                <span class="text-sm font-semibold" id="dash-present-val">—</span>
              </div>
              <div class="flex items-center justify-between">
                <div class="flex items-center gap-2"><div style="width:10px;height:10px;background:#f59e0b;border-radius:2px"></div><span class="text-sm">Late</span></div>
                <span class="text-sm font-semibold" id="dash-late-val">—</span>
              </div>
              <div class="flex items-center justify-between">
                <div class="flex items-center gap-2"><div style="width:10px;height:10px;background:#ef4444;border-radius:2px"></div><span class="text-sm">Absent</span></div>
                <span class="text-sm font-semibold" id="dash-absent-val">—</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- EMPLOYEES PAGE -->
      <div id="page-employees" class="page">
        <div class="filter-bar">
          <div class="search-wrap">
            <i class="fas fa-search"></i>
            <input id="emp-search" type="text" class="form-control" placeholder="Search by name, email or code..." />
          </div>
          <span class="text-sm text-muted" id="emp-count"></span>
          <button class="btn btn-primary" onclick="Pages.employees.openAdd()">
            <i class="fas fa-user-plus"></i> Register Employee
          </button>
        </div>

        <div class="card">
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Employee</th>
                  <th>Email</th>
                  <th>Department</th>
                  <th>Position</th>
                  <th>Face</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody id="employees-tbody">
                <tr><td colspan="7"><div class="table-loader"><div class="spinner"></div> Loading...</div></td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <!-- LIVE SCAN PAGE -->
      <div id="page-scan" class="page">
        <div class="scan-layout">
          <!-- Viewport -->
          <div class="camera-card">
            <div class="camera-viewport">
              <video id="camera-video" class="camera-video" autoplay muted playsinline style="display:none"></video>

              <div id="camera-placeholder" class="camera-placeholder">
                <i class="fas fa-camera"></i>
                <p>Camera is off</p>
                <p class="text-xs text-muted">Click "Start Camera" to begin scan</p>
              </div>

              <div class="camera-overlay" id="face-overlay" style="display:none;pointer-events:none">
                <div class="face-frame"></div>
              </div>
            </div>

            <div class="scan-status-bar">
              <div class="scan-indicator">
                <div class="scan-dot" id="scan-dot"></div>
                <span id="scan-text">Camera Off</span>
              </div>
              <span class="text-xs text-muted" id="scan-time"></span>
            </div>

            <div class="scan-actions">
              <button id="btn-start-cam" class="btn btn-primary">
                <i class="fas fa-video"></i> Start Camera
              </button>
              <button id="btn-stop-cam" class="btn btn-ghost" style="display:none">
                <i class="fas fa-video-slash"></i> Stop Camera
              </button>
              <button id="btn-capture" class="btn btn-accent" disabled>
                <i class="fas fa-camera"></i> Capture &amp; Scan
              </button>
              <button id="btn-auto-scan" class="btn btn-outline" disabled>
                <i class="fas fa-robot"></i> Auto Scan
              </button>
            </div>
          </div>

          <!-- Scans / Results Column -->
          <div style="display:flex;flex-direction:column;gap:16px">
            <div class="result-card">
              <div class="card-header" style="margin-bottom:0">
                <div class="card-title">Recognition Result</div>
              </div>
              <div id="result-placeholder" class="result-placeholder">
                <i class="fas fa-user-circle"></i>
                <p>Capture face frame to identify Employee ID</p>
              </div>
              <div id="recognition-result" class="recognition-result">
                <div class="result-success"></div>
                <div class="result-failure"></div>
              </div>
            </div>

            <div class="card">
              <div class="card-header">
                <div class="card-title">Recent Scans</div>
              </div>
              <div id="recent-scans-list">
                <p class="text-sm text-muted" style="text-align:center;padding:20px">No scans logged yet</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- REPORTS PAGE -->
      <div id="page-reports" class="page">
        <div class="card mb-4">
          <div class="flex items-center gap-3 flex-wrap">
            <div class="form-group" style="margin:0">
              <label class="form-label">From</label>
              <input id="report-start" type="date" class="form-control" />
            </div>
            <div class="form-group" style="margin:0">
              <label class="form-label">To</label>
              <input id="report-end" type="date" class="form-control" />
            </div>
            <div class="form-group" style="margin:0">
              <label class="form-label">Department</label>
              <input id="report-dept" type="text" class="form-control" placeholder="All departments" />
            </div>
            <div style="display:flex;gap:8px;align-items:flex-end;padding-top:20px">
              <button id="btn-fetch-report" class="btn btn-primary">
                <div class="spinner"></div>
                <span class="btn-text"><i class="fas fa-search"></i> Fetch Report</span>
              </button>
              <button id="btn-export-csv" class="btn btn-ghost"><i class="fas fa-file-csv"></i> CSV</button>
              <button id="btn-export-excel" class="btn btn-ghost"><i class="fas fa-file-excel"></i> Excel</button>
            </div>
          </div>
        </div>

        <!-- Summary -->
        <div class="stats-grid mb-4">
          <div class="stat-card indigo">
            <div class="stat-value" id="rep-total">—</div>
            <div class="stat-label">Total Employees</div>
          </div>
          <div class="stat-card cyan">
            <div class="stat-value" id="rep-present">—</div>
            <div class="stat-label">Present Records</div>
          </div>
          <div class="stat-card amber">
            <div class="stat-value" id="rep-late">—</div>
            <div class="stat-label">Late Records</div>
          </div>
          <div class="stat-card red">
            <div class="stat-value" id="rep-absent">—</div>
            <div class="stat-label">Absent</div>
          </div>
          <div class="stat-card green">
            <div class="stat-value" id="rep-rate">—</div>
            <div class="stat-label">Attendance Rate</div>
          </div>
        </div>

        <div class="card">
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Employee</th>
                  <th>Department</th>
                  <th>Check In</th>
                  <th>Check Out</th>
                  <th>Status</th>
                  <th>Confidence</th>
                </tr>
              </thead>
              <tbody id="report-tbody">
                <tr><td colspan="7"><div class="empty-state"><i class="fas fa-filter"></i><p>Select date range and click Fetch Report</p></div></td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>

    </div>
  </div>
</div>

<!-- MODAL — Register Employee -->
<div id="add-emp-modal" class="modal-backdrop">
  <div class="modal modal-lg">
    <div class="modal-header">
      <h2 class="modal-title"><i class="fas fa-user-plus" style="color:var(--primary)"></i> Register Employee</h2>
      <div class="modal-close" onclick="document.getElementById('add-emp-modal').classList.remove('open')">
        <i class="fas fa-times"></i>
      </div>
    </div>
    <div class="modal-body">
      <form id="add-emp-form" enctype="multipart/form-data">
        <div class="form-row">
          <div class="form-group">
            <label class="form-label">Employee Code *</label>
            <input name="employee_code" type="text" class="form-control" placeholder="e.g. EMP001" required />
          </div>
          <div class="form-group">
            <label class="form-label">Full Name *</label>
            <input name="name" type="text" class="form-control" placeholder="John Doe" required />
          </div>
          <div class="form-group">
            <label class="form-label">Email Address *</label>
            <input name="email" type="email" class="form-control" placeholder="john@company.com" required />
          </div>
          <div class="form-group">
            <label class="form-label">Phone</label>
            <input name="phone" type="text" class="form-control" placeholder="+1-555-0100" />
          </div>
          <div class="form-group">
            <label class="form-label">Department</label>
            <input name="department" type="text" class="form-control" placeholder="Engineering" />
          </div>
          <div class="form-group">
            <label class="form-label">Position</label>
            <input name="position" type="text" class="form-control" placeholder="Software Engineer" />
          </div>
        </div>

        <div class="form-group">
          <label class="form-label">Face Image (Recommended)</label>
          <div class="image-upload-zone">
            <input id="emp-face-input" name="face_image" type="file" accept="image/jpeg,image/png,image/webp" />
            <div id="emp-upload-placeholder">
              <div class="upload-icon"><i class="fas fa-cloud-upload-alt"></i></div>
              <div class="upload-text">Click or drag to upload face photo</div>
              <div class="upload-hint">JPEG, PNG, WEBP · Max 10 MB</div>
            </div>
            <img id="emp-img-preview" class="preview-img" src="" alt="" style="display:none" />
          </div>
        </div>
      </form>
    </div>
    <div class="modal-footer">
      <button class="btn btn-ghost" onclick="document.getElementById('add-emp-modal').classList.remove('open')">Cancel</button>
      <button id="add-emp-btn" class="btn btn-primary" onclick="document.getElementById('add-emp-form').requestSubmit()">
        <div class="spinner"></div>
        <span class="btn-text"><i class="fas fa-save"></i> Register</span>
      </button>
    </div>
  </div>
</div>

<!-- MODAL — Update Face -->
<div id="update-face-modal" class="modal-backdrop">
  <div class="modal">
    <div class="modal-header">
      <h2 class="modal-title"><i class="fas fa-camera" style="color:var(--accent)"></i> Update Face Image</h2>
      <div class="modal-close" onclick="document.getElementById('update-face-modal').classList.remove('open')">
        <i class="fas fa-times"></i>
      </div>
    </div>
    <div class="modal-body">
      <p class="text-sm text-secondary mb-4">
        Uploading photo for <strong id="update-face-emp-name"></strong>
      </p>
      <form id="update-face-form" enctype="multipart/form-data">
        <input type="hidden" id="update-face-emp-id" name="_id" />
        <div class="form-group">
          <div class="image-upload-zone">
            <input id="update-face-input" name="face_image" type="file" accept="image/jpeg,image/png,image/webp" required />
            <div id="update-upload-placeholder">
              <div class="upload-icon"><i class="fas fa-cloud-upload-alt"></i></div>
              <div class="upload-text">Click or drag to upload face photo</div>
            </div>
            <img id="update-img-preview" class="preview-img" src="" alt="" style="display:none" />
          </div>
        </div>
      </form>
    </div>
    <div class="modal-footer">
      <button class="btn btn-ghost" onclick="document.getElementById('update-face-modal').classList.remove('open')">Cancel</button>
      <button id="update-face-btn" class="btn btn-accent" onclick="document.getElementById('update-face-form').requestSubmit()">
        <div class="spinner"></div>
        <span class="btn-text"><i class="fas fa-upload"></i> Update Face</span>
      </button>
    </div>
  </div>
</div>

<!-- MODAL — Employee Details & Analytics -->
<div id="employee-detail-modal" class="modal-backdrop">
  <div class="modal" style="max-width: 1000px;">
    <div class="modal-header">
      <h2 class="modal-title"><i class="fas fa-user-circle" style="color:var(--primary)"></i> Employee Profile &amp; Analytics</h2>
      <div class="modal-close" onclick="document.getElementById('employee-detail-modal').classList.remove('open')">
        <i class="fas fa-times"></i>
      </div>
    </div>
    <div class="modal-body" style="padding: 20px; display: grid; grid-template-columns: 320px 1fr; gap: 20px; align-items: start;">
      <!-- Profile Card -->
      <div style="display: flex; flex-direction: column; gap: 20px;">
        <div class="card" style="padding: 16px; margin:0; text-align: center; border: 1px solid rgba(255,255,255,0.05);">
          <div class="emp-avatar" id="det-emp-avatar" style="width: 80px; height: 80px; font-size: 28px; margin: 0 auto 12px auto; display: flex; align-items: center; justify-content: center;">JD</div>
          <h3 id="det-emp-name" style="margin: 0 0 4px 0; font-size: 18px; color: var(--text-primary);">John Doe</h3>
          <p id="det-emp-code" style="margin: 0 0 12px 0; font-size: 13px; color: var(--primary);">EMP001</p>
          
          <div style="text-align: left; display: flex; flex-direction: column; gap: 8px; font-size: 13px; border-top: 1px solid rgba(255,255,255,0.05); padding-top: 12px;">
            <div class="flex items-center justify-between"><span class="text-muted">Email:</span><span id="det-emp-email" style="text-overflow: ellipsis; overflow: hidden; white-space: nowrap; max-width: 170px;">-</span></div>
            <div class="flex items-center justify-between"><span class="text-muted">Phone:</span><span id="det-emp-phone">-</span></div>
            <div class="flex items-center justify-between"><span class="text-muted">Department:</span><span id="det-emp-dept">-</span></div>
            <div class="flex items-center justify-between"><span class="text-muted">Position:</span><span id="det-emp-position">-</span></div>
            <div class="flex items-center justify-between"><span class="text-muted">Face Scan:</span><span id="det-emp-face">-</span></div>
            <div class="flex items-center justify-between"><span class="text-muted">Status:</span><span id="det-emp-status">-</span></div>
          </div>
          
          <div class="flex gap-2" style="margin-top: 16px;">
            <button class="btn btn-outline btn-sm btn-full" id="btn-det-edit-emp"><i class="fas fa-edit"></i> Edit Info</button>
            <button class="btn btn-outline btn-sm btn-full" id="btn-det-update-face"><i class="fas fa-camera"></i> Update Face</button>
          </div>
          <button class="btn btn-danger btn-sm btn-full" id="btn-det-remove-emp" style="margin-top: 8px;"><i class="fas fa-trash-alt"></i> Delete Employee</button>
        </div>

        <!-- Log custom Attendance -->
        <div class="card" style="padding: 16px; margin: 0; border: 1px solid rgba(255,255,255,0.05);">
          <h4 style="margin: 0 0 12px 0; font-size: 14px; color: var(--text-primary);"><i class="fas fa-edit" style="color:var(--primary)"></i> Log Custom Attendance</h4>
          <form id="det-log-form">
            <input type="hidden" id="det-log-emp-id" />
            <div class="form-group" style="margin-bottom: 10px;">
              <label class="form-label" style="font-size:11px; margin-bottom:4px;">Duty Date *</label>
              <input id="det-log-date" type="date" class="form-control form-control-sm" required />
            </div>
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 10px;">
              <div class="form-group" style="margin: 0;">
                <label class="form-label" style="font-size:11px; margin-bottom:4px;">Entry (In)</label>
                <input id="det-log-in" type="time" class="form-control form-control-sm" />
              </div>
              <div class="form-group" style="margin: 0;">
                <label class="form-label" style="font-size:11px; margin-bottom:4px;">Exit (Out)</label>
                <input id="det-log-out" type="time" class="form-control form-control-sm" />
              </div>
            </div>
            <div class="form-group" style="margin-bottom: 10px;">
              <label class="form-label" style="font-size:11px; margin-bottom:4px;">Status</label>
              <select id="det-log-status" class="filter-select form-control-sm" style="width: 100%; height: 32px;">
                <option value="Auto">Auto (Calculate)</option>
                <option value="Present">Present</option>
                <option value="Late">Late</option>
                <option value="Absent">Absent</option>
                <option value="Half Day">Half Day</option>
              </select>
            </div>
            <div class="form-group" style="margin-bottom: 12px;">
              <label class="form-label" style="font-size:11px; margin-bottom:4px;">Notes</label>
              <input id="det-log-notes" type="text" class="form-control form-control-sm" placeholder="e.g. Approved leave" />
            </div>
            <button type="submit" id="det-log-btn" class="btn btn-primary btn-sm btn-full" style="height:32px;">
              <div class="spinner"></div>
              <span class="btn-text"><i class="fas fa-save"></i> Save Attendance</span>
            </button>
          </form>
        </div>
      </div>

      <!-- Right Column: Graphs & Lists -->
      <div style="display: flex; flex-direction: column; gap: 20px;">
        <div class="card" style="padding: 16px; margin: 0; border: 1px solid rgba(255,255,255,0.05);">
          <div class="flex items-center gap-3 flex-wrap justify-between" style="border-bottom: 1px solid rgba(255,255,255,0.05); padding-bottom: 12px; margin-bottom: 12px;">
            <div class="flex items-center gap-2">
              <span class="text-sm text-secondary">Year:</span>
              <input id="det-year" type="number" class="form-control form-control-sm" style="width: 80px; height: 28px;" min="2020" max="2100" />
              <span class="text-sm text-secondary">Month:</span>
              <select id="det-month" class="filter-select form-control-sm" style="width: 100px; height: 28px; padding:2px;">
                <option value="1">January</option><option value="2">February</option><option value="3">March</option>
                <option value="4">April</option><option value="5">May</option><option value="6">June</option>
                <option value="7">July</option><option value="8">August</option><option value="9">September</option>
                <option value="10">October</option><option value="11">November</option><option value="12">December</option>
              </select>
            </div>
            <div class="flex items-center gap-3">
              <span class="text-xs text-muted">Yearly:</span>
              <span class="badge badge-active" id="det-yearly-pct">-</span>
            </div>
          </div>

          <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px;">
            <div style="background: rgba(255,255,255,0.02); padding: 10px; border-radius: 6px; text-align: center;">
              <div class="text-xs text-muted">Expected Days</div>
              <div id="det-stat-expected">-</div>
            </div>
            <div style="background: rgba(16,185,129,0.05); padding: 10px; border-radius: 6px; text-align: center;">
              <div class="text-xs text-muted" style="color: #10b981 !important;">Present Days</div>
              <div id="det-stat-present">-</div>
            </div>
            <div style="background: rgba(245,158,11,0.05); padding: 10px; border-radius: 6px; text-align: center;">
              <div class="text-xs text-muted" style="color: #f59e0b !important;">Late Days</div>
              <div id="det-stat-late">-</div>
            </div>
            <div style="background: rgba(239,68,68,0.05); padding: 10px; border-radius: 6px; text-align: center;">
              <div class="text-xs text-muted" style="color: #ef4444 !important;">Absent Days</div>
              <div id="det-stat-absent">-</div>
            </div>
          </div>
        </div>

        <div class="card" style="padding: 16px; margin: 0; border: 1px solid rgba(255,255,255,0.05);">
          <h4 style="margin: 0 0 12px 0; font-size: 14px; color: var(--text-primary);"><i class="fas fa-chart-line"></i> Monthly Breakdown (Selected Year)</h4>
          <div id="det-months-container" style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px;"></div>
        </div>

        <div class="card" style="padding: 16px; margin: 0; border: 1px solid rgba(255,255,255,0.05);">
          <h4 style="margin: 0 0 12px 0; font-size: 14px; color: var(--text-primary);"><i class="fas fa-history"></i> Monthly Logs</h4>
          <div class="table-wrap" style="max-height: 250px; overflow-y: auto;">
            <table style="font-size: 13px;">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Check In</th>
                  <th>Check Out</th>
                  <th>Status</th>
                  <th>Notes</th>
                </tr>
              </thead>
              <tbody id="det-tbody">
                <tr><td colspan="5" style="text-align: center; padding: 20px;" class="text-muted">Select an employee to load records</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  </div>
</div>

<!-- MODAL — Edit Employee -->
<div id="edit-emp-modal" class="modal-backdrop">
  <div class="modal modal-lg">
    <div class="modal-header">
      <h2 class="modal-title"><i class="fas fa-user-edit" style="color:var(--primary)"></i> Edit Employee Details</h2>
      <div class="modal-close" onclick="document.getElementById('edit-emp-modal').classList.remove('open')">
        <i class="fas fa-times"></i>
      </div>
    </div>
    <div class="modal-body">
      <form id="edit-emp-form">
        <input type="hidden" id="edit-emp-id" />
        <div class="form-row">
          <div class="form-group">
            <label class="form-label">Employee Code (Read-only)</label>
            <input id="edit-emp-code" type="text" class="form-control" readonly style="opacity:0.6; cursor:not-allowed;" />
          </div>
          <div class="form-group">
            <label class="form-label">Full Name *</label>
            <input id="edit-emp-name" name="name" type="text" class="form-control" required />
          </div>
          <div class="form-group">
            <label class="form-label">Email Address *</label>
            <input id="edit-emp-email" name="email" type="email" class="form-control" required />
          </div>
          <div class="form-group">
            <label class="form-label">Phone</label>
            <input id="edit-emp-phone" name="phone" type="text" class="form-control" />
          </div>
          <div class="form-group">
            <label class="form-label">Department</label>
            <input id="edit-emp-dept" name="department" type="text" class="form-control" />
          </div>
          <div class="form-group">
            <label class="form-label">Position</label>
            <input id="edit-emp-position" name="position" type="text" class="form-control" />
          </div>
        </div>
      </form>
    </div>
    <div class="modal-footer">
      <button class="btn btn-ghost" onclick="document.getElementById('edit-emp-modal').classList.remove('open')">Cancel</button>
      <button id="edit-emp-btn" class="btn btn-primary" onclick="document.getElementById('edit-emp-form').requestSubmit()">
        <div class="spinner"></div>
        <span class="btn-text"><i class="fas fa-save"></i> Save Changes</span>
      </button>
    </div>
  </div>
</div>

<script>
  document.getElementById('today-date').textContent =
    new Date().toLocaleDateString('en-US', { weekday:'long', year:'numeric', month:'long', day:'numeric' });
</script>

<!-- Chart.js and Modules -->
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<script src="/static/js/api.js"></script>
<script src="/static/js/app.js"></script>
</body>
</html>
```

---

#### 2. API Communication Layer (`static/js/api.js`)
Capsulates all REST calls to the FastAPI server and appends authentication headers dynamically.

```javascript
/**
 * AI Face Recognition Attendance System
 * API Client — fetch calls with JWT auth
 */

const API_BASE = 'http://127.0.0.1:8000';

// ── Token Management ─────────────────────────────────────────────────────────
const Auth = {
  getToken: ()  => localStorage.getItem('att_token'),
  setToken: (t) => localStorage.setItem('att_token', t),
  clearToken: ()=> localStorage.removeItem('att_token'),
  getUser:  ()  => JSON.parse(localStorage.getItem('att_user') || 'null'),
  setUser:  (u) => localStorage.setItem('att_user', JSON.stringify(u)),
  clearUser:()  => localStorage.removeItem('att_user'),
  isLoggedIn: ()=> !!localStorage.getItem('att_token'),
  logout: () => {
    localStorage.removeItem('att_token');
    localStorage.removeItem('att_user');
  }
};

// ── HTTP Fetch Wrapper ───────────────────────────────────────────────────────
async function http(method, path, body = null, isForm = false) {
  const headers = {};
  const token = Auth.getToken();
  if (token) headers['Authorization'] = `Bearer ${token}`;

  const opts = { method, headers };

  if (body) {
    if (isForm) {
      opts.body = body; // Send FormData directly
    } else {
      headers['Content-Type'] = 'application/json';
      opts.body = JSON.stringify(body);
    }
  }

  try {
    const res = await fetch(`${API_BASE}${path}`, opts);

    if (res.status === 401) {
      Auth.logout();
      window.Router?.navigate('login');
      throw new Error('Session expired. Please log in again.');
    }

    const ct = res.headers.get('content-type') || '';
    if (ct.includes('application/json')) {
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || data.message || `HTTP ${res.status}`);
      return data;
    } else {
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return res;
    }
  } catch (err) {
    if (err.name === 'TypeError' && err.message.includes('fetch')) {
      throw new Error('Cannot connect to server. Make sure FastAPI backend is running.');
    }
    throw err;
  }
}

// ── API Methods Namespace ────────────────────────────────────────────────────
const API = {
  // Auth
  login: (username, password) => {
    const form = new FormData();
    form.append('username', username);
    form.append('password', password);
    return http('POST', '/auth/login', form, true);
  },
  me: () => http('GET', '/auth/me'),

  // Employees
  employees: {
    list:   (params = {}) => {
      const qs = new URLSearchParams(params).toString();
      return http('GET', `/employees/?${qs}`);
    },
    get:    (id)  => http('GET', `/employees/${id}`),
    create: (form) => http('POST', '/employees/register', form, true),
    update: (id, data) => http('PUT', `/employees/${id}`, data),
    deactivate: (id) => http('DELETE', `/employees/${id}`),
    hardDelete: (id) => http('DELETE', `/employees/${id}/hard`),
    updateFace: (id, form) => http('POST', `/employees/${id}/update-face`, form, true),
  },

  // Attendance
  attendance: {
    mark:     (imageB64) => http('POST', '/attendance/mark', { image_base64: imageB64 }),
    today:    (dept)     => {
      const qs = dept ? `?department=${dept}` : '';
      return http('GET', `/attendance/today${qs}`);
    },
    report:   (params)  => {
      const qs = new URLSearchParams(params).toString();
      return http('GET', `/attendance/report?${qs}`);
    },
    analytics:(params)  => {
      const qs = new URLSearchParams(params).toString();
      return http('GET', `/attendance/analytics?${qs}`);
    },
    checkout: (empId)   => http('POST', `/attendance/checkout/${empId}`, {}),
    saveManual: (data) => http('POST', '/attendance/manual', data),
    employeeAnalytics: (empId, year, month) => http('GET', `/attendance/employee/${empId}/analytics?year=${year}&month=${month}`),
    exportCSV: async (params) => {
      const qs = new URLSearchParams(params).toString();
      return await http('GET', `/attendance/export-csv?${qs}`);
    },
    exportExcel: async (params) => {
      const qs = new URLSearchParams(params).toString();
      return await http('GET', `/attendance/export-excel?${qs}`);
    },
  },

  health: () => http('GET', '/health'),
};

// ── Download Blob Helper ─────────────────────────────────────────────────────
async function downloadFile(response, filename) {
  const blob = await response.blob();
  const url  = URL.createObjectURL(blob);
  const a    = document.createElement('a');
  a.href     = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}
```

---

#### 3. Main Logic Controller (`static/js/app.js`)
Configures navigation hooks, setups visual components (Chart.js charts), streams user cameras, captures frames, and submits images for matching.

```javascript
/**
 * AI Face Recognition Attendance System
 * Main Application Logic — SPA Router + Pages
 */

/* ════════════════════════════════════════════════
   UTILITIES
   ════════════════════════════════════════════════ */

const Toast = {
  show(message, type = 'info', duration = 4000) {
    const icons = { success: 'fa-check-circle', error: 'fa-times-circle', info: 'fa-info-circle', warning: 'fa-exclamation-triangle' };
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.innerHTML = `
      <i class="fas ${icons[type] || icons.info} toast-icon"></i>
      <span class="toast-msg">${message}</span>
      <i class="fas fa-times toast-close" onclick="this.parentElement.remove()"></i>`;
    container.appendChild(toast);
    setTimeout(() => {
      toast.classList.add('hiding');
      setTimeout(() => toast.remove(), 300);
    }, duration);
  }
};

function fmtDateTime(dt) {
  if (!dt) return '—';
  return new Date(dt).toLocaleString('en-US', { month: 'short', day: '2-digit', hour: '2-digit', minute: '2-digit' });
}

function fmtTime(dt) {
  if (!dt) return '—';
  return new Date(dt).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', hour12: true });
}

function fmtDate(dt) {
  if (!dt) return '—';
  return new Date(dt).toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: '2-digit' });
}

function todayStr() {
  return new Date().toISOString().split('T')[0];
}

function initials(name = '') {
  return name.split(' ').slice(0, 2).map(w => w[0]).join('').toUpperCase();
}

function statusBadge(status) {
  const map = { Present: 'badge-present', Late: 'badge-late', Absent: 'badge-absent' };
  return `<span class="badge ${map[status] || 'badge-absent'}">${status || 'Absent'}</span>`;
}

function setLoading(btn, loading) {
  if (!btn) return;
  if (loading) {
    btn.classList.add('loading');
    btn.disabled = true;
  } else {
    btn.classList.remove('loading');
    btn.disabled = false;
  }
}

/* ════════════════════════════════════════════════
   ROUTER
   ════════════════════════════════════════════════ */
const Router = {
  pages: ['dashboard', 'employees', 'scan', 'reports', 'login'],
  current: null,

  navigate(page) {
    if (!Auth.isLoggedIn() && page !== 'login') page = 'login';
    if (Auth.isLoggedIn() && page === 'login')  page = 'dashboard';

    this.current = page;

    const shell = document.getElementById('app-shell');
    const loginPage = document.getElementById('login-page');
    if (page === 'login') {
      loginPage.style.display = 'flex';
      shell.classList.remove('visible');
    } else {
      loginPage.style.display = 'none';
      shell.classList.add('visible');
    }

    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
    const el = document.getElementById(`page-${page}`);
    if (el) el.classList.add('active');

    document.querySelectorAll('.nav-item').forEach(n => {
      n.classList.toggle('active', n.dataset.page === page);
    });

    const titles = {
      dashboard: ['Dashboard', 'Overview & today\'s attendance'],
      employees: ['Employees', 'Manage employee records & face data'],
      scan:      ['Live Face Scan', 'Mark attendance via facial recognition'],
      reports:   ['Attendance Reports', 'View and export attendance data'],
    };
    const [title, subtitle] = titles[page] || ['', ''];
    document.getElementById('page-heading').textContent  = title;
    document.getElementById('page-subheading').textContent = subtitle;

    if (page === 'dashboard')  Pages.dashboard.load();
    if (page === 'employees')  Pages.employees.load();
    if (page === 'scan')       Pages.scan.init();
    if (page === 'reports')    Pages.reports.load();

    history.replaceState(null, '', `#${page}`);
  }
};
window.Router = Router;

/* ════════════════════════════════════════════════
   LOGIN VIEW HANDLER
   ════════════════════════════════════════════════ */
async function handleLogin(e) {
  e.preventDefault();
  const btn   = document.getElementById('login-btn');
  const user  = document.getElementById('login-username').value.trim();
  const pass  = document.getElementById('login-password').value;
  const errEl = document.getElementById('login-error');

  errEl.textContent = '';
  setLoading(btn, true);

  try {
    const data = await API.login(user, pass);
    Auth.setToken(data.access_token);

    const me = await API.me();
    Auth.setUser(me);

    document.getElementById('sidebar-username').textContent = me.username;
    document.getElementById('sidebar-user-initial').textContent = initials(me.username);
    document.getElementById('header-username').textContent = me.username;

    Router.navigate('dashboard');
    Toast.show(`Welcome back, ${me.username}!`, 'success');
  } catch (err) {
    errEl.textContent = err.message;
    Toast.show(err.message, 'error');
  } finally {
    setLoading(btn, false);
  }
}

/* ════════════════════════════════════════════════
   PAGES OBJECT
   ════════════════════════════════════════════════ */
const Pages = {

  /* ── Dashboard ── */
  dashboard: {
    chart: null,

    async load() {
      try {
        const [todayData, empData] = await Promise.all([
          API.attendance.today(),
          API.employees.list({ limit: 200 }),
        ]);

        const { summary, records } = todayData;

        document.getElementById('stat-present').textContent = summary.present;
        document.getElementById('stat-late').textContent = summary.late;
        document.getElementById('stat-absent').textContent = summary.absent;
        document.getElementById('stat-rate').textContent = summary.attendance_rate + '%';
        document.getElementById('stat-employees').textContent = empData.total;

        const tbody = document.getElementById('today-tbody');
        if (!records.length) {
          tbody.innerHTML = `<tr><td colspan="6"><div class="empty-state"><i class="fas fa-calendar-times"></i><h3>No scans logged today</h3></div></td></tr>`;
          return;
        }
        tbody.innerHTML = records.map(r => `
          <tr>
            <td>
              <div class="emp-cell">
                <div class="emp-avatar">${initials(r.employee_name)}</div>
                <div>
                  <div class="emp-name">${r.employee_name}</div>
                  <div class="emp-code">${r.employee_code}</div>
                </div>
              </div>
            </td>
            <td><span class="text-sm text-secondary">${r.department || '—'}</span></td>
            <td><span class="text-sm">${fmtTime(r.check_in)}</span></td>
            <td><span class="text-sm">${r.check_out ? fmtTime(r.check_out) : '<span class="badge badge-pending">Active</span>'}</span></td>
            <td>${statusBadge(r.status)}</td>
            <td>
              <div class="flex gap-2">
                ${!r.check_out ? `<button class="btn btn-ghost btn-sm" onclick="Pages.dashboard.checkout(${r.employee_id})"><i class="fas fa-sign-out-alt"></i> Out</button>` : ''}
              </div>
            </td>
          </tr>
        `).join('');

        this.renderDonut(summary);
      } catch (err) {
        Toast.show(err.message, 'error');
      }
    },

    renderDonut(summary) {
      const ctx = document.getElementById('donut-chart');
      if (!ctx) return;
      if (this.chart) this.chart.destroy();
      this.chart = new Chart(ctx, {
        type: 'doughnut',
        data: {
          labels: ['Present', 'Late', 'Absent'],
          datasets: [{
            data: [summary.present, summary.late, summary.absent],
            backgroundColor: ['#10b981', '#f59e0b', '#ef4444'],
            borderColor: '#111827',
            borderWidth: 3,
          }]
        },
        options: {
          cutout: '72%',
          plugins: {
            legend: { display: false },
          },
          animation: { animateRotate: true, duration: 800 }
        }
      });
    },

    async checkout(empId) {
      try {
        await API.attendance.checkout(empId);
        Toast.show('Check-out recorded successfully', 'success');
        this.load();
      } catch (err) {
        Toast.show(err.message, 'error');
      }
    }
  },

  /* ── Employees CRUD ── */
  employees: {
    list: [],

    async load(search = '') {
      const tbody = document.getElementById('employees-tbody');
      tbody.innerHTML = `<tr><td colspan="7"><div class="table-loader"><div class="spinner"></div> Loading employees...</div></td></tr>`;
      try {
        const params = { limit: 100 };
        if (search) params.search = search;
        const data = await API.employees.list(params);
        this.list = data.employees;
        document.getElementById('emp-count').textContent = `${data.total} employees`;
        this.render(data.employees);
      } catch (err) {
        Toast.show(err.message, 'error');
      }
    },

    render(employees) {
      const tbody = document.getElementById('employees-tbody');
      if (!employees.length) {
        tbody.innerHTML = `<tr><td colspan="7"><div class="empty-state"><i class="fas fa-users"></i><h3>No employees found</h3></div></td></tr>`;
        return;
      }
      tbody.innerHTML = employees.map(e => `
        <tr onclick="Pages.employees.openDetails(event, ${e.id})" style="cursor: pointer;">
          <td>
            <div class="emp-cell">
              <div class="emp-avatar">${initials(e.name)}</div>
              <div>
                <div class="emp-name">${e.name}</div>
                <div class="emp-code">${e.employee_code}</div>
              </div>
            </div>
          </td>
          <td><span class="text-sm">${e.email}</span></td>
          <td><span class="text-sm text-secondary">${e.department || '—'}</span></td>
          <td><span class="text-sm text-secondary">${e.position || '—'}</span></td>
          <td>${e.face_registered
            ? '<span class="badge badge-registered"><i class="fas fa-check"></i> Registered</span>'
            : '<span class="badge badge-pending"><i class="fas fa-clock"></i> Pending</span>'
          }</td>
          <td>${e.is_active
            ? '<span class="badge badge-active">Active</span>'
            : '<span class="badge badge-inactive">Inactive</span>'
          }</td>
          <td>
            <div class="flex gap-2">
              <button class="btn btn-ghost btn-sm" onclick="Pages.employees.openUpdateFace(${e.id}, '${e.name}')">
                <i class="fas fa-camera"></i>
              </button>
              <button class="btn btn-ghost btn-sm" onclick="Pages.employees.deactivate(${e.id}, '${e.name}')">
                <i class="fas fa-user-slash"></i>
              </button>
            </div>
          </td>
        </tr>
      `).join('');
    },

    openDetails(event, id) {
      if (event.target.closest('button') || event.target.closest('.flex.gap-2')) return;
      this.showDetailsModal(id);
    },

    async showDetailsModal(id) {
      try {
        const emp = await API.employees.get(id);
        
        document.getElementById('det-emp-avatar').textContent = initials(emp.name);
        document.getElementById('det-emp-name').textContent = emp.name;
        document.getElementById('det-emp-code').textContent = emp.employee_code;
        document.getElementById('det-emp-email').textContent = emp.email;
        document.getElementById('det-emp-phone').textContent = emp.phone || '—';
        document.getElementById('det-emp-dept').textContent = emp.department || '—';
        document.getElementById('det-emp-position').textContent = emp.position || '—';
        
        document.getElementById('det-emp-face').innerHTML = emp.face_registered
          ? '<span class="badge badge-registered"><i class="fas fa-check"></i> Registered</span>'
          : '<span class="badge badge-pending"><i class="fas fa-clock"></i> Pending</span>';
        
        document.getElementById('det-emp-status').innerHTML = emp.is_active
          ? '<span class="badge badge-active">Active</span>'
          : '<span class="badge badge-inactive">Inactive</span>';
        
        document.getElementById('btn-det-update-face').onclick = () => {
          document.getElementById('employee-detail-modal').classList.remove('open');
          this.openUpdateFace(emp.id, emp.name);
        };

        document.getElementById('btn-det-edit-emp').onclick = () => {
          this.openEditEmployee(emp);
        };
        
        document.getElementById('btn-det-remove-emp').onclick = () => {
          this.hardDelete(emp.id, emp.name);
        };

        document.getElementById('det-log-emp-id').value = emp.id;
        document.getElementById('det-log-date').value = todayStr();
        document.getElementById('det-log-in').value = '';
        document.getElementById('det-log-out').value = '';
        document.getElementById('det-log-status').value = 'Auto';
        document.getElementById('det-log-notes').value = '';

        const now = new Date();
        document.getElementById('det-year').value = now.getFullYear();
        document.getElementById('det-month').value = now.getMonth() + 1;

        await this.loadAnalytics(emp.id);

        document.getElementById('employee-detail-modal').classList.add('open');
      } catch (err) {
        Toast.show(err.message, 'error');
      }
    },

    async loadAnalytics(empId) {
      const year = parseInt(document.getElementById('det-year').value);
      const month = parseInt(document.getElementById('det-month').value);
      const tbody = document.getElementById('det-tbody');
      
      tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; padding: 20px;"><div class="spinner" style="margin: 0 auto;"></div></td></tr>`;
      
      try {
        const data = await API.attendance.employeeAnalytics(empId, year, month);
        
        const stats = data.yearly_stats;
        document.getElementById('det-yearly-pct').textContent = stats.attendance_percentage.toFixed(1) + '%';
        document.getElementById('det-stat-expected').textContent = stats.total_expected_days;
        document.getElementById('det-stat-present').textContent = stats.present_days;
        document.getElementById('det-stat-late').textContent = stats.late_days;
        document.getElementById('det-stat-absent').textContent = stats.absent_days;
        
        const monthsNames = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
        const monthsContainer = document.getElementById('det-months-container');
        
        monthsContainer.innerHTML = data.monthly_breakdown.map(item => {
          const pct = item.attendance_percentage;
          const color = pct >= 80 ? '#10b981' : pct >= 60 ? '#f59e0b' : '#ef4444';
          const name = monthsNames[item.month - 1];
          return `
            <div style="background: rgba(255,255,255,0.01); padding: 8px; border-radius: 6px; border: 1px solid rgba(255,255,255,0.02); display: flex; flex-direction: column; align-items: center; justify-content: center;">
              <span class="text-xs font-semibold text-muted">${name}</span>
              <span style="font-size: 13px; font-weight: 700; color: ${color}; margin-top: 2px;">${pct.toFixed(0)}%</span>
            </div>
          `;
        }).join('');
        
        const records = data.monthly_records;
        if (!records.length) {
          tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; padding: 20px;" class="text-muted">No attendance logs for this month</td></tr>`;
          return;
        }
        
        tbody.innerHTML = records.map(r => {
          let checkInTime = '—';
          if (r.check_in) {
            checkInTime = new Date(r.check_in).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', hour12: false });
          }
          let checkOutTime = '—';
          if (r.check_out) {
            checkOutTime = new Date(r.check_out).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', hour12: false });
          }
          
          return `
            <tr>
              <td style="padding: 8px 12px; font-weight: 500;">${fmtDate(r.attendance_date)}</td>
              <td style="padding: 8px 12px;">${checkInTime}</td>
              <td style="padding: 8px 12px;">${checkOutTime}</td>
              <td style="padding: 8px 12px;">${statusBadge(r.status)}</td>
              <td style="padding: 8px 12px;" class="text-secondary">${r.notes || '—'}</td>
            </tr>
          `;
        }).join('');
      } catch (err) {
        tbody.innerHTML = `<tr><td colspan="5" style="text-align: center; padding: 20px;" class="text-danger">${err.message}</td></tr>`;
      }
    },

    async hardDelete(id, name) {
      if (!confirm(`Are you sure you want to permanently delete "${name}"?`)) return;
      try {
        await API.employees.hardDelete(id);
        Toast.show(`${name} permanently removed`, 'success');
        document.getElementById('employee-detail-modal').classList.remove('open');
        this.load();
      } catch (err) {
        Toast.show(err.message, 'error');
      }
    },

    async submitManualLog(e) {
      e.preventDefault();
      const empId = document.getElementById('det-log-emp-id').value;
      const dateVal = document.getElementById('det-log-date').value;
      const checkInTime = document.getElementById('det-log-in').value;
      const checkOutTime = document.getElementById('det-log-out').value;
      let statusVal = document.getElementById('det-log-status').value;
      const notes = document.getElementById('det-log-notes').value.trim();
      const btn = document.getElementById('det-log-btn');
      
      setLoading(btn, true);
      try {
        let check_in = null;
        let check_out = null;
        
        if (checkInTime) check_in = dateVal + 'T' + checkInTime;
        if (checkOutTime) check_out = dateVal + 'T' + checkOutTime;
        
        const payload = {
          employee_id: parseInt(empId),
          attendance_date: dateVal,
          check_in,
          check_out,
          status: statusVal === 'Auto' ? null : statusVal,
          notes: notes || null
        };
        
        const result = await API.attendance.saveManual(payload);
        Toast.show(result.message, 'success');
        
        await this.loadAnalytics(empId);
      } catch (err) {
        Toast.show(err.message, 'error');
      } finally {
        setLoading(btn, false);
      }
    },

    async deactivate(id, name) {
      if (!confirm(`Deactivate "${name}"?`)) return;
      try {
        await API.employees.deactivate(id);
        Toast.show(`${name} deactivated`, 'success');
        this.load();
      } catch (err) {
        Toast.show(err.message, 'error');
      }
    },

    openEditEmployee(emp) {
      document.getElementById('edit-emp-id').value = emp.id;
      document.getElementById('edit-emp-code').value = emp.employee_code;
      document.getElementById('edit-emp-name').value = emp.name;
      document.getElementById('edit-emp-email').value = emp.email;
      document.getElementById('edit-emp-phone').value = emp.phone || '';
      document.getElementById('edit-emp-dept').value = emp.department || '';
      document.getElementById('edit-emp-position').value = emp.position || '';
      
      document.getElementById('edit-emp-modal').classList.add('open');
    },

    async submitEditEmployee(e) {
      e.preventDefault();
      const id = document.getElementById('edit-emp-id').value;
      const btn = document.getElementById('edit-emp-btn');
      
      setLoading(btn, true);
      try {
        const payload = {
          name: document.getElementById('edit-emp-name').value.trim(),
          email: document.getElementById('edit-emp-email').value.trim(),
          phone: document.getElementById('edit-emp-phone').value.trim() || null,
          department: document.getElementById('edit-emp-dept').value.trim() || null,
          position: document.getElementById('edit-emp-position').value.trim() || null
        };
        
        await API.employees.update(id, payload);
        Toast.show('Employee details saved!', 'success');
        document.getElementById('edit-emp-modal').classList.remove('open');
        this.showDetailsModal(id);
        this.load();
      } catch (err) {
        Toast.show(err.message, 'error');
      } finally {
        setLoading(btn, false);
      }
    },

    openAdd() {
      document.getElementById('add-emp-form').reset();
      document.getElementById('emp-img-preview').style.display = 'none';
      document.getElementById('emp-upload-placeholder').style.display = 'block';
      document.getElementById('add-emp-modal').classList.add('open');
    },

    openUpdateFace(id, name) {
      document.getElementById('update-face-emp-id').value = id;
      document.getElementById('update-face-emp-name').textContent = name;
      document.getElementById('update-face-modal').classList.add('open');
    },

    async submitAdd(e) {
      e.preventDefault();
      const btn = document.getElementById('add-emp-btn');
      setLoading(btn, true);
      try {
        const form = new FormData(document.getElementById('add-emp-form'));
        await API.employees.create(form);
        Toast.show('Employee registered successfully!', 'success');
        document.getElementById('add-emp-modal').classList.remove('open');
        this.load();
      } catch (err) {
        Toast.show(err.message, 'error');
      } finally {
        setLoading(btn, false);
      }
    },

    async submitUpdateFace(e) {
      e.preventDefault();
      const btn = document.getElementById('update-face-btn');
      const id  = document.getElementById('update-face-emp-id').value;
      setLoading(btn, true);
      try {
        const form = new FormData(document.getElementById('update-face-form'));
        await API.employees.updateFace(id, form);
        Toast.show('Face image updated!', 'success');
        document.getElementById('update-face-modal').classList.remove('open');
        this.load();
      } catch (err) {
        Toast.show(err.message, 'error');
      } finally {
        setLoading(btn, false);
      }
    },

    previewImage(input, previewId, placeholderId) {
      const file = input.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = (e) => {
        const img = document.getElementById(previewId);
        img.src = e.target.result;
        img.style.display = 'block';
        document.getElementById(placeholderId).style.display = 'none';
      };
      reader.readAsDataURL(file);
    }
  },

  /* ── Live Scanner ── */
  scan: {
    stream: null,
    scanning: false,
    autoMode: false,
    autoInterval: null,
    recentScans: [],

    init() {
      this.updateIndicator('ready', 'Camera Ready');
    },

    async startCamera() {
      try {
        const video = document.getElementById('camera-video');
        const placeholder = document.getElementById('camera-placeholder');

        this.stream = await navigator.mediaDevices.getUserMedia({
          video: { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: 'user' }
        });
        video.srcObject = this.stream;
        video.style.display = 'block';
        placeholder.style.display = 'none';

        document.getElementById('btn-start-cam').style.display = 'none';
        document.getElementById('btn-stop-cam').style.display  = 'inline-flex';
        document.getElementById('btn-capture').disabled = false;
        document.getElementById('btn-auto-scan').disabled = false;

        this.updateIndicator('active', 'Camera Live');
      } catch (err) {
        Toast.show('Camera access denied: ' + err.message, 'error');
        this.updateIndicator('error', 'Camera Error');
      }
    },

    stopCamera() {
      if (this.stream) {
        this.stream.getTracks().forEach(t => t.stop());
        this.stream = null;
      }
      this.stopAutoScan();

      const video = document.getElementById('camera-video');
      video.srcObject = null;
      video.style.display = 'none';
      document.getElementById('camera-placeholder').style.display = 'flex';
      document.getElementById('btn-start-cam').style.display  = 'inline-flex';
      document.getElementById('btn-stop-cam').style.display   = 'none';
      document.getElementById('btn-capture').disabled = true;
      document.getElementById('btn-auto-scan').disabled = true;

      this.updateIndicator('ready', 'Camera Off');
    },

    captureFrame() {
      const video = document.getElementById('camera-video');
      if (!video.srcObject) return null;
      const canvas = document.createElement('canvas');
      canvas.width  = video.videoWidth  || 640;
      canvas.height = video.videoHeight || 480;
      canvas.getContext('2d').drawImage(video, 0, 0);
      return canvas.toDataURL('image/jpeg', 0.85);
    },

    async markAttendance() {
      if (this.scanning) return;
      const base64 = this.captureFrame();
      if (!base64) return;

      this.scanning = true;
      this.updateIndicator('active', 'Recognizing...');
      document.getElementById('btn-capture').disabled = true;

      document.getElementById('result-placeholder').style.display = 'none';
      document.getElementById('recognition-result').classList.add('visible');
      document.querySelector('.result-success').classList.remove('show');
      document.querySelector('.result-failure').classList.remove('show');

      try {
        const result = await API.attendance.mark(base64);

        if (result.success) {
          this.showSuccess(result);
          this.updateIndicator('success', result.action === 'check_in' ? 'Checked In' : 'Checked Out');
          this.addRecentScan(result);
        } else {
          this.showFailure(result);
          this.updateIndicator('error', 'Not Recognized');
        }
      } catch (err) {
        this.showFailure({ message: err.message });
        this.updateIndicator('error', 'Error');
      } finally {
        this.scanning = false;
        setTimeout(() => {
          document.getElementById('btn-capture').disabled = false;
          this.updateIndicator('active', 'Camera Live');
        }, 2000);
      }
    },

    showSuccess(result) {
      const el = document.querySelector('.result-success');
      const actionText = result.action === 'check_in' ? 'Checked In' : 'Checked Out';
      const actionIcon = result.action === 'check_in' ? 'fa-sign-in-alt' : 'fa-sign-out-alt';

      el.innerHTML = `
        <div class="result-icon-wrap"><i class="fas fa-check-circle"></i></div>
        <div class="result-name">${result.employee_name || 'Employee'}</div>
        <div class="result-sub">${result.message || actionText}</div>
        <div class="result-meta">
          <span class="result-tag"><i class="fas fa-id-badge"></i> ${result.employee_code || ''}</span>
          <span class="result-tag"><i class="fas ${actionIcon}"></i> ${actionText}</span>
          <span class="result-tag"><i class="fas fa-clock"></i> ${new Date().toLocaleTimeString()}</span>
        </div>
        ${result.confidence_score != null ? `
          <div style="width:100%;margin-top:16px;">
            <div class="confidence-label"><span>Confidence</span><span>${(result.confidence_score * 100).toFixed(1)}%</span></div>
            <div class="confidence-bar"><div class="confidence-fill" style="width:${result.confidence_score * 100}%"></div></div>
          </div>` : ''}
      `;
      el.classList.add('show');
      Toast.show(result.message, 'success', 5000);
    },

    showFailure(result) {
      const el = document.querySelector('.result-failure');
      el.innerHTML = `
        <div class="result-icon-wrap"><i class="fas fa-times-circle"></i></div>
        <div class="result-name">Not Recognized</div>
        <div class="result-sub">${result.message || 'Face could not be matched'}</div>
      `;
      el.classList.add('show');
    },

    toggleAutoScan() {
      const btn = document.getElementById('btn-auto-scan');
      if (this.autoMode) {
        this.stopAutoScan();
        btn.innerHTML = '<i class="fas fa-robot"></i> Auto Scan';
        btn.className = btn.className.replace('btn-danger', 'btn-outline');
        Toast.show('Auto scan stopped', 'info');
      } else {
        this.autoMode = true;
        this.autoInterval = setInterval(() => this.markAttendance(), 5000);
        btn.innerHTML = '<i class="fas fa-stop"></i> Stop Auto';
        btn.className = btn.className.replace('btn-outline', 'btn-danger');
        Toast.show('Auto scan enabled (every 5 seconds)', 'info');
      }
    },

    stopAutoScan() {
      this.autoMode = false;
      clearInterval(this.autoInterval);
    },

    updateIndicator(type, text) {
      const dot = document.getElementById('scan-dot');
      const txt = document.getElementById('scan-text');
      dot.className = 'scan-dot';
      if (type === 'active')  dot.classList.add('active');
      if (type === 'success') dot.classList.add('success');
      if (type === 'error')   dot.classList.add('error');
      txt.textContent = text;
    },

    addRecentScan(result) {
      this.recentScans.unshift({ ...result, time: new Date() });
      if (this.recentScans.length > 8) this.recentScans.pop();
      this.renderRecentScans();
    },

    renderRecentScans() {
      const el = document.getElementById('recent-scans-list');
      if (!this.recentScans.length) {
        el.innerHTML = '<p class="text-sm text-muted" style="text-align:center;padding:20px;">No scans logged</p>';
        return;
      }
      el.innerHTML = this.recentScans.map(s => `
        <div class="recent-scan-item">
          <div class="scan-emp-avatar">${initials(s.employee_name || '?')}</div>
          <div class="scan-emp-info">
            <div class="scan-emp-name">${s.employee_name || 'Unknown'}</div>
            <div class="scan-emp-time">${s.action === 'check_in' ? 'Check In' : 'Check Out'} • ${s.time.toLocaleTimeString()}</div>
          </div>
          ${statusBadge(s.status)}
        </div>
      `).join('');
    }
  },

  /* ── Reports Report Views ── */
  reports: {
    async load() {
      const today = todayStr();
      document.getElementById('report-start').value = today;
      document.getElementById('report-end').value   = today;
    },

    async fetchReport() {
      const start  = document.getElementById('report-start').value;
      const end    = document.getElementById('report-end').value;
      const dept   = document.getElementById('report-dept').value;
      const btn    = document.getElementById('btn-fetch-report');

      if (!start || !end) return;

      setLoading(btn, true);
      const tbody = document.getElementById('report-tbody');
      tbody.innerHTML = `<tr><td colspan="7"><div class="table-loader"><div class="spinner"></div> Fetching report...</div></td></tr>`;

      try {
        const params = { start_date: start, end_date: end };
        if (dept) params.department = dept;
        const data = await API.attendance.report(params);

        const { summary, records } = data;
        document.getElementById('rep-total').textContent  = summary.total_employees;
        document.getElementById('rep-present').textContent = summary.present;
        document.getElementById('rep-late').textContent   = summary.late;
        document.getElementById('rep-absent').textContent = summary.absent;
        document.getElementById('rep-rate').textContent   = summary.attendance_rate + '%';

        if (!records.length) {
          tbody.innerHTML = `<tr><td colspan="7"><div class="empty-state"><h3>No records found</h3></div></td></tr>`;
          return;
        }

        tbody.innerHTML = records.map(r => `
          <tr>
            <td>${fmtDate(r.attendance_date)}</td>
            <td>
              <div class="emp-cell">
                <div class="emp-avatar" style="width:28px;height:28px;font-size:10px">${initials(r.employee_name)}</div>
                <div>
                  <div class="emp-name">${r.employee_name}</div>
                  <div class="emp-code">${r.employee_code}</div>
                </div>
              </div>
            </td>
            <td><span class="text-sm text-secondary">${r.department || '—'}</span></td>
            <td><span class="text-sm">${fmtTime(r.check_in)}</span></td>
            <td><span class="text-sm">${r.check_out ? fmtTime(r.check_out) : '<span class="badge badge-pending">Active</span>'}</span></td>
            <td>${statusBadge(r.status)}</td>
            <td><span class="text-xs text-muted">${r.confidence_score != null ? (r.confidence_score * 100).toFixed(0) + '%' : '—'}</span></td>
          </tr>
        `).join('');
      } catch (err) {
        Toast.show(err.message, 'error');
      } finally {
        setLoading(btn, false);
      }
    },

    async exportCSV() {
      const start = document.getElementById('report-start').value;
      const end   = document.getElementById('report-end').value;
      if (!start || !end) return;
      try {
        const res = await API.attendance.exportCSV({ start_date: start, end_date: end });
        await downloadFile(res, `attendance_${start}_${end}.csv`);
      } catch (err) { Toast.show(err.message, 'error'); }
    },

    async exportExcel() {
      const start = document.getElementById('report-start').value;
      const end   = document.getElementById('report-end').value;
      if (!start || !end) return;
      try {
        const res = await API.attendance.exportExcel({ start_date: start, end_date: end });
        await downloadFile(res, `attendance_${start}_${end}.xlsx`);
      } catch (err) { Toast.show(err.message, 'error'); }
    }
  }
};

/* ════════════════════════════════════════════════
   BOOTSTRAP EVENT LISTENER HANDLERS
   ════════════════════════════════════════════════ */
document.addEventListener('DOMContentLoaded', () => {
  document.getElementById('login-form').addEventListener('submit', handleLogin);

  document.querySelectorAll('.nav-item[data-page]').forEach(item => {
    item.addEventListener('click', () => Router.navigate(item.dataset.page));
  });

  document.getElementById('btn-logout').addEventListener('click', () => {
    Auth.logout();
    Pages.scan.stopCamera();
    Router.navigate('login');
    Toast.show('Logged out successfully', 'info');
  });

  let searchTimer;
  document.getElementById('emp-search').addEventListener('input', (e) => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(() => Pages.employees.load(e.target.value), 400);
  });

  document.getElementById('emp-face-input').addEventListener('change', function() {
    Pages.employees.previewImage(this, 'emp-img-preview', 'emp-upload-placeholder');
  });
  document.getElementById('update-face-input').addEventListener('change', function() {
    Pages.employees.previewImage(this, 'update-img-preview', 'update-upload-placeholder');
  });

  document.getElementById('add-emp-form').addEventListener('submit', (e) => Pages.employees.submitAdd(e));
  document.getElementById('update-face-form').addEventListener('submit', (e) => Pages.employees.submitUpdateFace(e));
  document.getElementById('det-log-form').addEventListener('submit', (e) => Pages.employees.submitManualLog(e));
  document.getElementById('edit-emp-form').addEventListener('submit', (e) => Pages.employees.submitEditEmployee(e));

  document.getElementById('det-year').addEventListener('change', () => {
    const empId = document.getElementById('det-log-emp-id').value;
    if (empId) Pages.employees.loadAnalytics(parseInt(empId));
  });
  document.getElementById('det-month').addEventListener('change', () => {
    const empId = document.getElementById('det-log-emp-id').value;
    if (empId) Pages.employees.loadAnalytics(parseInt(empId));
  });

  document.querySelectorAll('.modal-backdrop').forEach(modal => {
    modal.addEventListener('click', (e) => {
      if (e.target === modal) modal.classList.remove('open');
    });
  });

  document.getElementById('btn-start-cam').addEventListener('click',  () => Pages.scan.startCamera());
  document.getElementById('btn-stop-cam').addEventListener('click',   () => Pages.scan.stopCamera());
  document.getElementById('btn-capture').addEventListener('click',    () => Pages.scan.markAttendance());
  document.getElementById('btn-auto-scan').addEventListener('click',  () => Pages.scan.toggleAutoScan());

  document.getElementById('btn-fetch-report').addEventListener('click', () => Pages.reports.fetchReport());
  document.getElementById('btn-export-csv').addEventListener('click',   () => Pages.reports.exportCSV());
  document.getElementById('btn-export-excel').addEventListener('click', () => Pages.reports.exportExcel());

  const hash = location.hash.replace('#', '') || 'login';
  if (Auth.isLoggedIn()) {
    const me = Auth.getUser();
    if (me) {
      document.getElementById('sidebar-username').textContent = me.username;
      document.getElementById('sidebar-user-initial').textContent = initials(me.username);
      document.getElementById('header-username').textContent = me.username;
    }
    Router.navigate(hash === 'login' ? 'dashboard' : hash);
  } else {
    Router.navigate('login');
  }
});
```

---

#### 4. Premium Interface Styles (`static/css/app.css`)
Custom CSS layout representing the dark styling and responsive configurations.

```css
/* =============================================
   AI Face Recognition Attendance System
   Premium Dark UI — app.css
   ============================================= */

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

:root {
  --bg-base:       #080c14;
  --bg-surface:    #0d1321;
  --bg-card:       #111827;
  --bg-card-hover: #151f30;
  --bg-input:      #1a2236;
  --border:        rgba(99,102,241,0.15);
  --border-bright: rgba(99,102,241,0.4);

  --primary:       #6366f1;
  --primary-light: #818cf8;
  --primary-dark:  #4f46e5;
  --accent:        #06b6d4;
  --accent-light:  #22d3ee;
  --success:       #10b981;
  --warning:       #f59e0b;
  --danger:        #ef4444;

  --text-primary:  #f1f5f9;
  --text-secondary:#94a3b8;
  --text-muted:    #475569;

  --sidebar-w:     260px;
  --header-h:      64px;

  --radius-sm:  8px;
  --radius-md:  12px;
  --radius-lg:  16px;
  --radius-xl:  24px;

  --shadow-card: 0 4px 24px rgba(0,0,0,0.4);
  --shadow-glow: 0 0 40px rgba(99,102,241,0.15);
  --transition:  0.25s cubic-bezier(0.4,0,0.2,1);
}

*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
body {
  font-family: 'Inter', system-ui, sans-serif;
  background: var(--bg-base);
  color: var(--text-primary);
  min-height: 100vh;
  overflow-x: hidden;
  line-height: 1.6;
}
a { text-decoration: none; color: inherit; }
button { cursor: pointer; font-family: inherit; }

::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: var(--bg-surface); }
::-webkit-scrollbar-thumb { background: var(--primary); border-radius: 3px; }

#login-page {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  background:
    radial-gradient(ellipse 80% 60% at 20% 50%, rgba(99,102,241,0.12) 0%, transparent 60%),
    radial-gradient(ellipse 60% 60% at 80% 30%, rgba(6,182,212,0.08) 0%, transparent 60%),
    var(--bg-base);
}

.login-card {
  width: 100%;
  max-width: 420px;
  padding: 48px;
  background: rgba(17,24,39,0.85);
  backdrop-filter: blur(20px);
  border: 1px solid var(--border);
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-card), var(--shadow-glow);
}

.login-logo {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 32px;
}
.login-logo .logo-icon {
  width: 48px; height: 48px;
  background: linear-gradient(135deg, var(--primary), var(--accent));
  border-radius: 12px;
  display: flex; align-items: center; justify-content: center;
  font-size: 22px;
}
.login-logo .logo-text h2 {
  font-size: 18px; font-weight: 700; color: var(--text-primary);
  line-height: 1.2;
}

.form-group { margin-bottom: 18px; }
.form-label {
  display: block;
  font-size: 13px; font-weight: 500;
  color: var(--text-secondary);
  margin-bottom: 6px;
}
.form-control {
  width: 100%;
  padding: 11px 14px;
  background: var(--bg-input);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  color: var(--text-primary);
  font-size: 14px;
  outline: none;
  transition: all var(--transition);
}
.form-control:focus {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px rgba(99,102,241,0.15);
}

.input-icon-wrap { position: relative; }
.input-icon-wrap .form-control { padding-left: 40px; }
.input-icon-wrap .icon {
  position: absolute; left: 13px; top: 50%; transform: translateY(-50%);
  color: var(--text-muted); font-size: 15px;
}

.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 8px;
  padding: 11px 20px;
  border: none; border-radius: var(--radius-sm);
  font-size: 14px; font-weight: 600;
  transition: all var(--transition);
}
.btn-primary {
  background: linear-gradient(135deg, var(--primary), var(--primary-dark));
  color: #fff;
  box-shadow: 0 4px 15px rgba(99,102,241,0.35);
}
.btn-primary:hover { transform: translateY(-1px); }
.btn-accent { background: linear-gradient(135deg, var(--accent), #0891b2); color: #fff; }
.btn-outline { background: transparent; border: 1px solid var(--border-bright); color: var(--text-secondary); }
.btn-outline:hover { background: rgba(99,102,241,0.08); color: var(--text-primary); }
.btn-ghost { background: rgba(255,255,255,0.05); color: var(--text-secondary); border: 1px solid var(--border); }
.btn-sm { padding: 7px 14px; font-size: 12px; }
.btn-lg { padding: 14px 28px; font-size: 15px; }
.btn-full { width: 100%; }

.spinner {
  width: 14px; height: 14px;
  border: 2px solid rgba(255,255,255,0.3);
  border-top-color: #fff;
  border-radius: 50%;
  animation: spin 0.7s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }

#app-shell { display: none; height: 100vh; overflow: hidden; }
#app-shell.visible { display: flex; }

.sidebar {
  width: var(--sidebar-w);
  height: 100vh;
  background: var(--bg-surface);
  border-right: 1px solid var(--border);
  display: flex; flex-direction: column;
  position: fixed; left: 0; top: 0; z-index: 100;
}
.sidebar-header { padding: 20px; border-bottom: 1px solid var(--border); }
.sidebar-brand { display: flex; align-items: center; gap: 12px; }
.brand-icon {
  width: 40px; height: 40px;
  background: linear-gradient(135deg, var(--primary), var(--accent));
  border-radius: 10px;
  display: flex; align-items: center; justify-content: center;
  font-size: 18px;
}
.brand-name { font-size: 14px; font-weight: 700; color: var(--text-primary); }
.brand-sub { font-size: 11px; color: var(--text-muted); }

.sidebar-nav { flex: 1; padding: 12px 0; overflow-y: auto; }
.nav-section-label { padding: 8px 20px 4px; font-size: 10px; color: var(--text-muted); text-transform: uppercase; }
.nav-item {
  display: flex; align-items: center; gap: 12px;
  padding: 10px 20px; margin: 2px 8px; border-radius: var(--radius-sm);
  font-size: 14px; color: var(--text-secondary); cursor: pointer;
  transition: all var(--transition);
}
.nav-item:hover { background: rgba(99,102,241,0.08); color: var(--text-primary); }
.nav-item.active {
  background: linear-gradient(90deg, rgba(99,102,241,0.2), rgba(99,102,241,0.08));
  color: var(--primary-light);
  border-left: 3px solid var(--primary);
}

.sidebar-footer { padding: 16px 20px; border-top: 1px solid var(--border); }
.user-card { display: flex; align-items: center; gap: 10px; padding: 10px; background: var(--bg-card); border-radius: var(--radius-sm); }
.user-avatar {
  width: 34px; height: 34px;
  background: linear-gradient(135deg, var(--primary), var(--accent));
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-size: 14px; font-weight: 700; color: #fff;
}

.main-wrap { margin-left: var(--sidebar-w); flex: 1; display: flex; flex-direction: column; height: 100vh; overflow: hidden; }
.top-header {
  height: var(--header-h); background: var(--bg-surface); border-bottom: 1px solid var(--border);
  padding: 0 28px; display: flex; align-items: center; justify-content: space-between;
}
.page-title h1 { font-size: 18px; font-weight: 700; }
.page-title p { font-size: 12px; color: var(--text-muted); }
.header-actions { display: flex; align-items: center; gap: 12px; }

.status-badge {
  display: flex; align-items: center; gap: 6px; padding: 5px 12px;
  background: rgba(16,185,129,0.1); border: 1px solid rgba(16,185,129,0.2);
  border-radius: 20px; font-size: 12px; color: var(--success);
}
.status-dot { width: 6px; height: 6px; background: var(--success); border-radius: 50%; }

.page-content { flex: 1; overflow-y: auto; padding: 24px 28px; }
.page { display: none; animation: fadeUp 0.3s ease; }
.page.active { display: block; }
@keyframes fadeUp {
  from { opacity: 0; transform: translateY(12px); }
  to   { opacity: 1; transform: translateY(0); }
}

.card { background: var(--bg-card); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: 20px; }
.card-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
.card-title { font-size: 15px; font-weight: 600; }
.card-subtitle { font-size: 12px; color: var(--text-muted); }

.stats-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 16px; margin-bottom: 24px; }
.stat-card {
  background: var(--bg-card); border: 1px solid var(--border); border-radius: var(--radius-lg);
  padding: 20px; position: relative; overflow: hidden; transition: all var(--transition);
}
.stat-card:hover { transform: translateY(-2px); box-shadow: var(--shadow-card); }
.stat-card::before { content: ''; position: absolute; top: 0; left: 0; right: 0; height: 3px; }
.stat-card.indigo::before { background: var(--primary); }
.stat-card.cyan::before   { background: var(--accent); }
.stat-card.green::before  { background: var(--success); }
.stat-card.amber::before  { background: var(--warning); }
.stat-card.red::before    { background: var(--danger); }

.stat-icon { width: 44px; height: 44px; border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 20px; margin-bottom: 14px; }
.stat-card.indigo .stat-icon { background: rgba(99,102,241,0.15); color: var(--primary-light); }
.stat-card.cyan .stat-icon { background: rgba(6,182,212,0.15); color: var(--accent-light); }
.stat-value { font-size: 28px; font-weight: 800; }
.stat-label { font-size: 13px; color: var(--text-secondary); }

.table-wrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; }
thead tr { border-bottom: 1px solid var(--border); }
th { padding: 10px 14px; text-align: left; font-size: 11px; color: var(--text-muted); text-transform: uppercase; }
td { padding: 12px 14px; font-size: 13px; border-bottom: 1px solid rgba(255,255,255,0.03); }
tbody tr:hover { background: rgba(255,255,255,0.02); }

.badge { display: inline-flex; align-items: center; gap: 4px; padding: 3px 10px; border-radius: 20px; font-size: 11px; font-weight: 600; }
.badge-present { background: rgba(16,185,129,0.1); color: #34d399; border: 1px solid rgba(16,185,129,0.2); }
.badge-late    { background: rgba(245,158,11,0.1); color: #fbbf24; border: 1px solid rgba(245,158,11,0.2); }
.badge-absent  { background: rgba(239,68,68,0.1);  color: #f87171; border: 1px solid rgba(239,68,68,0.2); }
.badge-active  { background: rgba(16,185,129,0.1); color: #34d399; }
.badge-registered { background: rgba(99,102,241,0.1); color: var(--primary-light); }
.badge-pending { background: rgba(245,158,11,0.1); color: #fbbf24; }

.emp-cell { display: flex; align-items: center; gap: 10px; }
.emp-avatar {
  width: 34px; height: 34px; border-radius: 50%;
  background: linear-gradient(135deg, var(--primary), var(--accent));
  display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 700; color: #fff;
}
.emp-name { font-weight: 600; }
.emp-code { font-size: 11px; color: var(--text-muted); }

.modal-backdrop {
  display: none; position: fixed; inset: 0; z-index: 200;
  background: rgba(0,0,0,0.6); backdrop-filter: blur(4px);
  align-items: center; justify-content: center; padding: 20px;
}
.modal-backdrop.open { display: flex; }
.modal {
  background: var(--bg-card); border: 1px solid var(--border); border-radius: var(--radius-xl);
  width: 100%; max-width: 540px; max-height: 90vh; overflow-y: auto;
  box-shadow: 0 25px 80px rgba(0,0,0,0.5);
}
.modal-lg { max-width: 700px; }
.modal-header { display: flex; align-items: center; justify-content: space-between; padding: 20px 24px 0; }
.modal-title { font-size: 18px; font-weight: 700; }
.modal-close {
  width: 32px; height: 32px; background: rgba(255,255,255,0.05); border: 1px solid var(--border);
  border-radius: 8px; display: flex; align-items: center; justify-content: center; cursor: pointer;
}
.modal-body { padding: 20px 24px; }
.modal-footer { padding: 0 24px 20px; display: flex; align-items: center; justify-content: flex-end; gap: 10px; }

.form-row { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.image-upload-zone {
  border: 2px dashed var(--border-bright); border-radius: var(--radius-md);
  padding: 28px; text-align: center; cursor: pointer; position: relative;
}
.image-upload-zone input { position: absolute; inset: 0; opacity: 0; cursor: pointer; }
.upload-icon { font-size: 32px; color: var(--text-muted); }
.preview-img { width: 80px; height: 80px; border-radius: 50%; object-fit: cover; border: 3px solid var(--primary); margin: 0 auto 8px; }

.scan-layout { display: grid; grid-template-columns: 1fr 380px; gap: 20px; }
.camera-card { background: var(--bg-card); border: 1px solid var(--border); border-radius: var(--radius-xl); overflow: hidden; }
.camera-viewport { position: relative; aspect-ratio: 4/3; background: #000; }
.camera-video { width: 100%; height: 100%; object-fit: cover; }
.camera-overlay { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; }
.face-frame {
  width: 200px; height: 200px; border: 2px solid var(--accent); border-radius: 50%;
  animation: pulse-frame 2s ease-in-out infinite;
}
@keyframes pulse-frame {
  0%,100% { box-shadow: 0 0 0 0 rgba(6,182,212,0.4); }
  50%      { box-shadow: 0 0 0 16px rgba(6,182,212,0); }
}
.camera-placeholder { position: absolute; inset: 0; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 12px; }
.camera-placeholder i { font-size: 52px; color: var(--text-muted); }

.scan-status-bar { padding: 12px 20px; display: flex; align-items: center; justify-content: space-between; border-top: 1px solid var(--border); }
.scan-indicator { display: flex; align-items: center; gap: 8px; font-size: 13px; }
.scan-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--text-muted); }
.scan-dot.active { background: var(--accent); }
.scan-dot.success { background: var(--success); }
.scan-dot.error { background: var(--danger); }
.scan-actions { padding: 16px 20px; display: flex; gap: 10px; }

.result-card { background: var(--bg-card); border: 1px solid var(--border); border-radius: var(--radius-xl); padding: 20px; }
.result-placeholder { display: flex; flex-direction: column; align-items: center; justify-content: center; padding: 32px 16px; gap: 12px; }
.result-placeholder i { font-size: 40px; color: var(--text-muted); }

.result-success, .result-failure { display: none; flex-direction: column; align-items: center; padding: 20px 0; }
.result-success.show { display: flex; }
.result-failure.show { display: flex; }
.result-icon-wrap { width: 72px; height: 72px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 32px; margin-bottom: 14px; }
.result-success .result-icon-wrap { background: rgba(16,185,129,0.15); color: var(--success); }
.result-failure .result-icon-wrap { background: rgba(239,68,68,0.15); color: var(--danger); }
.result-name { font-size: 20px; font-weight: 700; }
.result-sub { font-size: 13px; color: var(--text-secondary); }
.result-meta { display: flex; flex-wrap: wrap; gap: 8px; justify-content: center; margin-top: 10px; }
.result-tag { display: inline-flex; align-items: center; gap: 6px; padding: 5px 12px; background: var(--bg-input); border-radius: 20px; font-size: 12px; }

.confidence-bar { width: 100%; height: 6px; background: var(--bg-input); border-radius: 3px; overflow: hidden; margin-top: 16px; }
.confidence-fill { height: 100%; background: linear-gradient(90deg, var(--primary), var(--accent)); }
.confidence-label { display: flex; justify-content: space-between; font-size: 11px; margin-top: 4px; }

.recent-scan-item { display: flex; align-items: center; gap: 12px; padding: 10px 0; border-bottom: 1px solid rgba(255,255,255,0.04); }
.scan-emp-avatar { width: 36px; height: 36px; border-radius: 50%; background: linear-gradient(135deg, var(--primary), var(--accent)); display: flex; align-items: center; justify-content: center; font-size: 13px; color: #fff; }
.scan-emp-info { flex: 1; }
.scan-emp-name { font-size: 13px; font-weight: 600; }
.scan-emp-time { font-size: 11px; color: var(--text-muted); }

.filter-bar { display: flex; align-items: center; gap: 10px; margin-bottom: 16px; }
.search-wrap { position: relative; flex: 1; }
.search-wrap input { padding-left: 36px; }
.search-wrap i { position: absolute; left: 11px; top: 50%; transform: translateY(-50%); color: var(--text-muted); }
.filter-select { padding: 10px 14px; background: var(--bg-input); border: 1px solid var(--border); border-radius: var(--radius-sm); color: var(--text-primary); font-size: 13px; cursor: pointer; }

.empty-state { display: flex; flex-direction: column; align-items: center; padding: 48px 20px; }
.empty-state i { font-size: 40px; color: var(--text-muted); }

#toast-container { position: fixed; top: 20px; right: 20px; z-index: 9999; display: flex; flex-direction: column; gap: 8px; }
.toast { display: flex; align-items: center; gap: 10px; padding: 12px 16px; background: var(--bg-card); border: 1px solid var(--border); border-radius: var(--radius-md); box-shadow: 0 8px 30px rgba(0,0,0,0.4); min-width: 280px; }
.toast.success { border-color: var(--success); }
.toast.error { border-color: var(--danger); }
.toast-icon { font-size: 16px; }
.toast.success .toast-icon { color: var(--success); }
.toast.error .toast-icon { color: var(--danger); }
.toast-msg { font-size: 13px; }
.toast-close { margin-left: auto; cursor: pointer; color: var(--text-muted); }

.flex { display: flex; }
.items-center { align-items: center; }
.justify-between { justify-content: space-between; }
.gap-2 { gap: 8px; }
.gap-3 { gap: 12px; }
.flex-wrap { flex-wrap: wrap; }
.mb-4 { margin-bottom: 16px; }
```

---

### Step 12: Containerization & DevOps Setup

#### 1. Docker Build Instructions (`Dockerfile`)
Sets up container environments, downloads OS dependency bundles for Python image compilation (`dlib` requirements), copies paths, compiles packages, and structures servers.

```dockerfile
# Dockerfile — Python 3.11 + dlib + face_recognition
FROM python:3.11-slim

LABEL maintainer="AI Attendance System"
LABEL version="1.0.0"
LABEL description="AI Face Recognition Attendance System"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system compilation packages for dlib and OpenCV
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    cmake \
    g++ \
    gcc \
    libboost-python-dev \
    libboost-thread-dev \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libatlas-base-dev \
    libopenblas-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy dependency configs
COPY requirements.txt .

# Pre-compile dlib separately then install requirements
RUN pip install --upgrade pip setuptools wheel && \
    pip install dlib && \
    pip install -r requirements.txt

COPY . .

# Generate storage paths
RUN mkdir -p images static

EXPOSE 8000

# Health check probe
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
```

#### 2. Service Orchestration (`docker-compose.yml`)
Connects the backend and database containers.

```yaml
version: '3.9'

services:

  # FastAPI Backend
  backend:
    build:
      context: .
      dockerfile: Dockerfile
    container_name: attendance_backend
    restart: unless-stopped
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: mysql+mysqlconnector://root:${MYSQL_ROOT_PASSWORD:-password}@mysql:3306/attendance_system
      SECRET_KEY: ${SECRET_KEY:-CHANGE_THIS_IN_PRODUCTION}
      ALGORITHM: HS256
      ACCESS_TOKEN_EXPIRE_MINUTES: 480
      ADMIN_USERNAME: ${ADMIN_USERNAME:-admin}
      ADMIN_PASSWORD: ${ADMIN_PASSWORD:-admin123}
      ADMIN_EMAIL: ${ADMIN_EMAIL:-admin@company.com}
      FACE_TOLERANCE: 0.5
      WORK_START_TIME: "09:00"
      LATE_THRESHOLD_MINUTES: 15
    volumes:
      - employee_images:/app/images
      - static_files:/app/static
    depends_on:
      mysql:
        condition: service_healthy
    networks:
      - attendance_network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 5
      start_period: 60s

  # MySQL 8 Database
  mysql:
    image: mysql:8.0
    container_name: attendance_mysql
    restart: unless-stopped
    ports:
      - "3306:3306"
    environment:
      MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD:-password}
      MYSQL_DATABASE: attendance_system
      MYSQL_CHARACTER_SET_SERVER: utf8mb4
      MYSQL_COLLATION_SERVER: utf8mb4_unicode_ci
    volumes:
      - mysql_data:/var/lib/mysql
      - ./init.sql:/docker-entrypoint-initdb.d/init.sql:ro
    networks:
      - attendance_network
    command: --default-authentication-plugin=mysql_native_password
             --character-set-server=utf8mb4
             --collation-server=utf8mb4_unicode_ci
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost", "-u", "root", "-p${MYSQL_ROOT_PASSWORD:-password}"]
      interval: 10s
      timeout: 5s
      retries: 10
      start_period: 30s

  # phpMyAdmin (Optional DB Admin UI)
  phpmyadmin:
    image: phpmyadmin:latest
    container_name: attendance_phpmyadmin
    restart: unless-stopped
    ports:
      - "8080:80"
    environment:
      PMA_HOST: mysql
      PMA_PORT: 3306
      MYSQL_ROOT_PASSWORD: ${MYSQL_ROOT_PASSWORD:-password}
    depends_on:
      - mysql
    networks:
      - attendance_network
    profiles:
      - tools

volumes:
  mysql_data:
    driver: local
  employee_images:
    driver: local
  static_files:
    driver: local

networks:
  attendance_network:
    driver: bridge
```

---

## 🏃 Running and Deploying the System

### Method A: Local Host Shells
1. **Prepare Virtual Environment**:
   ```bash
   python -m venv venv
   # Windows
   .\venv\Scripts\activate
   # Linux/MacOS
   source venv/bin/activate
   ```
2. **Install Libraries**:
   ```bash
   pip install --upgrade pip setuptools wheel
   pip install dlib
   pip install -r requirements.txt
   ```
3. **Database Configuration**:
   Create a local database named `attendance_system` inside your MySQL server. Set up environment variables inside your `.env` file to match.
4. **Seed Database**:
   ```bash
   python scripts/db_seed.py
   ```
5. **Run Development Server**:
   ```bash
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```
6. **Open Dashboard**:
   Go to `http://localhost:8000` in your web browser. Login using `admin` / `admin123`.

### Method B: Docker Containers
1. **Spin up Backend + Database**:
   ```bash
   docker-compose up --build
   ```
   *To include phpMyAdmin UI:*
   ```bash
   docker-compose --profile tools up --build
   ```
2. **Accessing Services**:
   - Web application dashboard: `http://localhost:8000`
   - Interactive Swagger API: `http://localhost:8000/docs`
   - Database manager (phpMyAdmin): `http://localhost:8080` (use username `root` and the configured password)

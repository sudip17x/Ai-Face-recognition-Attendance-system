# 🤖 AI Face Recognition Attendance System

[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-green.svg)](https://fastapi.tiangolo.com)
[![OpenCV](https://img.shields.io/badge/OpenCV-4.9-red.svg)](https://opencv.org)
[![MySQL](https://img.shields.io/badge/MySQL-8.0-orange.svg)](https://mysql.com)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](https://docker.com)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> A production-ready, AI-powered attendance management system using real-time
> facial recognition to automatically mark employee attendance — no manual input required.

---

## ✨ Features

| Category | Features |
|---|---|
| **AI / Vision** | Real-time face detection, 128-d face encoding, multi-face matching with confidence scores |
| **Authentication** | JWT Bearer tokens, bcrypt password hashing, role-based access (admin / superadmin) |
| **Employee Mgmt** | Full CRUD, face image upload, soft delete, search & filter |
| **Attendance** | Auto check-in/out via face scan, manual override, late detection |
| **Reports** | Daily dashboard, date-range reports, per-employee history, monthly analytics |
| **Export** | CSV and Excel (.xlsx) downloads |
| **DevOps** | Docker + docker-compose, health checks, GZip compression, CORS |

---

## 🏗️ Architecture

```
Client / Camera
      │
      ▼
  FastAPI Backend (uvicorn)
      │
      ├── /auth/*          JWT authentication
      ├── /employees/*     Employee management
      └── /attendance/*    Attendance + reports
            │
            ├── OpenCV       Face detection
            ├── face_recognition  Face encoding & matching
            └── SQLAlchemy   MySQL ORM
                  │
                  ▼
              MySQL 8 Database
```

---

## 📁 Project Structure

```
face-recognition-attendance/
│
├── app/
│   ├── __init__.py
│   ├── main.py           # FastAPI app, lifespan, middleware
│   ├── config.py         # Pydantic settings from .env
│   ├── database.py       # SQLAlchemy engine & session
│   ├── models.py         # ORM models (Employee, Attendance, Admin)
│   ├── schemas.py        # Pydantic request/response schemas
│   ├── auth.py           # JWT + bcrypt + admin seed
│   ├── recognition.py    # Face encoding & matching engine
│   ├── utils.py          # Image save, CSV/Excel export, helpers
│   └── routers/
│       ├── auth.py       # POST /auth/login, GET /auth/me
│       ├── employee.py   # CRUD /employees/*
│       └── attendance.py # /attendance/* (mark, reports, export)
│
├── images/               # Employee face images (auto-created)
├── static/               # Static assets (auto-created)
├── init.sql              # MySQL Docker init script
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env                  # Environment config (DO NOT COMMIT)
├── .gitignore
├── .dockerignore
└── README.md
```

---

## 🚀 Quick Start

### Option A — Local Development (Recommended)

#### Prerequisites
- Python 3.11+
- MySQL 8.0
- CMake (for dlib/face_recognition)
- Visual Studio Build Tools (Windows) or gcc (Linux/Mac)

#### 1. Clone & Set Up Environment

```bash
git clone https://github.com/yourname/face-recognition-attendance.git
cd face-recognition-attendance

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Linux/Mac)
source venv/bin/activate
```

#### 2. Install Dependencies

> **Windows users:** Install CMake first from https://cmake.org/download/
> Then install Visual Studio Build Tools (C++ workload).

```bash
pip install --upgrade pip setuptools wheel

# Install dlib separately (required by face_recognition)
pip install dlib

# Install all other dependencies
pip install -r requirements.txt
```

#### 3. Configure Database

Login to MySQL and create the database:
```sql
CREATE DATABASE attendance_system CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

#### 4. Configure Environment

Edit `.env` with your MySQL credentials:
```env
DATABASE_URL=mysql+mysqlconnector://root:YOUR_PASSWORD@localhost/attendance_system
SECRET_KEY=your-super-secret-key-change-this
ADMIN_USERNAME=admin
ADMIN_PASSWORD=admin123
```

#### 5. Run the Server

If you have activated your virtual environment:
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Alternatively, you can run directly using the virtual environment's Python/uvicorn path:

**On Windows:**
```powershell
.\venv\Scripts\python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**On Linux/macOS:**
```bash
./venv/bin/uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

#### 6. Open Swagger UI

```
http://127.0.0.1:8000/docs
```

---

### Option B — Docker (One Command)

```bash
# Start backend + MySQL + (optional) phpMyAdmin
docker-compose up --build

# With phpMyAdmin at http://localhost:8080
docker-compose --profile tools up --build
```

---

## 📡 API Reference

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/login` | Login → get JWT token |
| GET | `/auth/me` | Current admin profile |
| POST | `/auth/admins` | Create admin *(superadmin only)* |

### Employees

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/employees/register` | Register employee + optional face image |
| GET | `/employees/` | List employees (search, filter, paginate) |
| GET | `/employees/{id}` | Get single employee |
| PUT | `/employees/{id}` | Update employee info |
| DELETE | `/employees/{id}` | Deactivate employee (soft delete) |
| POST | `/employees/{id}/update-face` | Re-upload face image |
| GET | `/employees/by-code/{code}` | Find by employee code |

### Attendance

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/attendance/mark` | Mark attendance via base64 camera image |
| POST | `/attendance/checkout/{id}` | Manual admin check-out |
| GET | `/attendance/today` | Today's dashboard + summary |
| GET | `/attendance/report` | Date-range report |
| GET | `/attendance/employee/{id}` | Per-employee history |
| GET | `/attendance/analytics` | Monthly analytics per employee |
| GET | `/attendance/export-csv` | Download CSV |
| GET | `/attendance/export-excel` | Download Excel |

---

## 🔐 Authentication Flow

```
POST /auth/login
Body: { "username": "admin", "password": "admin123" }

Response:
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGci...",
  "token_type": "bearer",
  "expires_in": 28800,
  "admin_username": "admin"
}

Use token in header:
Authorization: Bearer <access_token>
```

---

## 🤖 Face Recognition Flow

```
1. Register employee:
   POST /employees/register
   Form data: name, email, employee_code + face_image file

2. System generates 128-dimensional face encoding and stores in DB

3. Mark attendance:
   POST /attendance/mark
   Body: { "image_base64": "data:image/jpeg;base64,..." }

4. System:
   a. Decodes base64 image
   b. Detects faces using OpenCV
   c. Generates face encoding (face_recognition)
   d. Compares against all registered employees
   e. Finds closest match within tolerance (default: 0.5)
   f. Records check-in OR check-out in MySQL
   g. Returns result with confidence score
```

---

## ⚙️ Configuration Reference

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `mysql+...@localhost/attendance_system` | MySQL connection string |
| `SECRET_KEY` | *(change this!)* | JWT signing key |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `480` | Token validity (8 hours) |
| `ADMIN_USERNAME` | `admin` | Default admin username |
| `ADMIN_PASSWORD` | `admin123` | Default admin password |
| `FACE_TOLERANCE` | `0.5` | Lower = stricter matching (0.0–1.0) |
| `WORK_START_TIME` | `09:00` | Work day start (24h format) |
| `LATE_THRESHOLD_MINUTES` | `15` | Grace period before marking Late |

---

## 🗄️ Database Schema

```
employees
├── id (PK)
├── employee_code (UNIQUE)
├── name
├── email (UNIQUE)
├── phone
├── department
├── position
├── face_encoding (LONGTEXT — JSON array)
├── image_path
├── face_registered (BOOL)
├── is_active (BOOL)
└── created_at

attendance
├── id (PK)
├── employee_id (FK → employees.id)
├── check_in (DATETIME)
├── check_out (DATETIME)
├── attendance_date (DATE) ─── UNIQUE per employee per day
├── status (Present|Late|Absent|Half Day)
├── confidence_score (FLOAT)
└── notes

admins
├── id (PK)
├── username (UNIQUE)
├── email (UNIQUE)
├── hashed_password (bcrypt)
├── is_superadmin (BOOL)
└── last_login
```

---

## 🐳 Docker Reference

```bash
# Start all services
docker-compose up --build

# Start with phpMyAdmin
docker-compose --profile tools up --build

# Stop
docker-compose down

# Stop and remove volumes (WARNING: deletes all data)
docker-compose down -v

# View logs
docker-compose logs -f backend
docker-compose logs -f mysql

# Rebuild only backend
docker-compose up --build backend
```

---

## 🔧 Troubleshooting

### `dlib` / `face_recognition` installation fails on Windows
```bash
# Install CMake from https://cmake.org/download/ first
# Then install Visual Studio Build Tools with "Desktop development with C++"
# Then:
pip install dlib==19.24.2
pip install face_recognition
```

### MySQL connection refused
- Ensure MySQL service is running: `services.msc` → MySQL80
- Check credentials in `.env` match your MySQL installation
- Ensure `attendance_system` database exists

### No face detected in image
- Ensure the image is well-lit and frontal
- Face should occupy at least 20% of the frame
- Try reducing `FACE_TOLERANCE` in `.env` (e.g., `0.6`)

### Camera not opening
- Check camera index in `recognition.py` (default: `0`)
- Run `python -c "from app.recognition import list_available_cameras; print(list_available_cameras())"`

---

## 🛣️ Future Roadmap

- [ ] Anti-spoofing (liveness detection)
- [ ] Mask recognition
- [ ] Emotion-based insights
- [ ] Role-Based Access Control (RBAC)
- [ ] Multi-factor authentication
- [ ] Encrypted face data at rest
- [ ] Kubernetes deployment
- [ ] CI/CD with GitHub Actions
- [ ] Nginx reverse proxy
- [ ] Real-time WebSocket notifications

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

## 👨‍💻 Resume Description

> Developed an AI-powered Face Recognition Attendance System using **FastAPI**, **OpenCV**,
> **face_recognition**, and **MySQL**. Implemented real-time attendance tracking, JWT-secured
> admin authentication, face encoding generation & matching with confidence scoring, attendance
> analytics reporting (daily/monthly), CSV/Excel export, and Docker-based containerized deployment.

---

*Built with ❤️ using Python, FastAPI, and AI*

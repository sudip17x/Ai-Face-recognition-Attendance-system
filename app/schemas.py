"""
AI Face Recognition Attendance System
Pydantic Schemas for Request/Response Validation
"""

from pydantic import BaseModel, EmailStr, Field, validator, model_validator
from typing import Optional, List, Any
from datetime import datetime, date, time
from enum import Enum


# ── Enums ─────────────────────────────────────────────────────────────────────

class AttendanceStatusEnum(str, Enum):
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
    employee_code: str = Field(..., min_length=2, max_length=50, example="EMP001")
    name: str = Field(..., min_length=2, max_length=100, example="John Doe")
    email: EmailStr = Field(..., example="john.doe@company.com")
    phone: Optional[str] = Field(None, max_length=20, example="+1-555-0100")
    department: Optional[str] = Field(None, max_length=100, example="Engineering")
    position: Optional[str] = Field(None, max_length=100, example="Software Engineer")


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

    class Config:
        from_attributes = True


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
    """Request body for marking attendance via base64 image."""
    image_base64: str = Field(
        ...,
        description="Base64-encoded JPEG/PNG image captured from camera",
        example="data:image/jpeg;base64,/9j/4AAQ...",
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

    class Config:
        from_attributes = True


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
    status: Optional[AttendanceStatusEnum] = None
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
    username: str = Field(..., example="admin")
    password: str = Field(..., example="admin123")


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

    class Config:
        from_attributes = True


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


class HealthResponse(BaseSchema):
    status: str
    version: str
    database: str
    timestamp: datetime

"""
AI Face Recognition Attendance System
Attendance Router — Mark, Check-out, Reports, Analytics, Export
"""

import logging
from datetime import date, datetime, timedelta, timezone
from typing import List, Optional

from fastapi import (
    APIRouter, Depends, HTTPException, Query,
    Response, status
)
from sqlalchemy import and_, func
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


# ── Internal Helpers ──────────────────────────────────────────────────────────

def _load_known_encodings(db: Session):
    """
    Load all active employees with face encodings from DB.

    Returns:
        Tuple (encodings_list, ids_list)
    """
    employees = (
        db.query(models.Employee)
        .filter(
            models.Employee.is_active == True,       # noqa: E712
            models.Employee.face_registered == True,  # noqa: E712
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
    """Convert an Attendance ORM record to a flat dict for export."""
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
    """Build an AttendanceResponse schema from an ORM record."""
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


# ── Mark Attendance ───────────────────────────────────────────────────────────

@router.post(
    "/mark",
    response_model=schemas.AttendanceMarkResponse,
    summary="Mark attendance via face recognition",
    description=(
        "Submit a base64-encoded camera image. The system will detect and "
        "recognize the face, then record check-in or check-out accordingly."
    ),
)
def mark_attendance(
    request: schemas.AttendanceMarkRequest,
    db: Session = Depends(get_db),
):
    """
    Core attendance marking endpoint.
    - First scan of the day → Check-In
    - Second scan of the day → Check-Out
    - No auth required (called from attendance terminal/kiosk).
    """
    today = date.today()
    now = datetime.now()

    # Load all registered face encodings
    known_encodings, known_ids = _load_known_encodings(db)

    if not known_encodings:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No registered employee faces found. Please register employees first.",
        )

    # Run face recognition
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

    # Fetch employee details
    employee = db.query(models.Employee).filter(
        models.Employee.id == employee_id,
        models.Employee.is_active == True,  # noqa: E712
    ).first()

    if not employee:
        return schemas.AttendanceMarkResponse(
            success=False,
            message="Recognized employee account is no longer active.",
        )

    # Check existing attendance record for today
    existing = db.query(models.Attendance).filter(
        and_(
            models.Attendance.employee_id == employee_id,
            models.Attendance.attendance_date == today,
        )
    ).first()

    if existing is None:
        # ── Check-In ──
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

        logger.info(
            f"Check-In: {employee.name} ({employee.employee_code}) "
            f"at {now.strftime('%H:%M:%S')} — status={attendance_status}"
        )
        return schemas.AttendanceMarkResponse(
            success=True,
            message=f"Check-In successful! Good {'morning' if now.hour < 12 else 'day'}, {employee.name.split()[0]}!",
            employee_id=employee.id,
            employee_name=employee.name,
            employee_code=employee.employee_code,
            action="check_in",
            timestamp=now,
            confidence_score=confidence_score,
            status=attendance_status,
        )

    elif existing.check_out is None:
        # ── Check-Out ──
        existing.check_out = now
        db.commit()

        # Calculate work duration
        duration = now - existing.check_in
        hours, remainder = divmod(int(duration.total_seconds()), 3600)
        minutes = remainder // 60

        logger.info(
            f"Check-Out: {employee.name} ({employee.employee_code}) "
            f"at {now.strftime('%H:%M:%S')} — duration={hours}h {minutes}m"
        )
        return schemas.AttendanceMarkResponse(
            success=True,
            message=(
                f"Check-Out successful! Goodbye, {employee.name.split()[0]}! "
                f"You worked for {hours}h {minutes}m today."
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
        # Already checked out
        return schemas.AttendanceMarkResponse(
            success=False,
            message=(
                f"{employee.name} has already completed attendance for today "
                f"(Check-in: {existing.check_in.strftime('%H:%M')}, "
                f"Check-out: {existing.check_out.strftime('%H:%M')})."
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
    """Admin-initiated check-out for an employee (if face recognition fails)."""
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


# ── Today's Attendance ─────────────────────────────────────────────────────────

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
    """Return today's full attendance records with a summary dashboard."""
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

    # Total active employees for absent calculation
    emp_query = db.query(models.Employee).filter(models.Employee.is_active == True)  # noqa: E712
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


# ── Date-Range Report ─────────────────────────────────────────────────────────

@router.get(
    "/report",
    response_model=schemas.AttendanceReportResponse,
    summary="Get attendance report by date range",
)
def get_attendance_report(
    start_date: date = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: date = Query(..., description="End date (YYYY-MM-DD)"),
    employee_id: Optional[int] = Query(None, description="Filter by employee ID"),
    department: Optional[str] = Query(None, description="Filter by department"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by status"),
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    """Retrieve attendance records for a date range with optional filters."""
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
        models.Employee.is_active == True  # noqa: E712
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


# ── Per-Employee History ───────────────────────────────────────────────────────

@router.get(
    "/employee/{employee_id}",
    response_model=List[schemas.AttendanceResponse],
    summary="Get attendance history for a specific employee",
)
def get_employee_attendance(
    employee_id: int,
    days: int = Query(30, ge=1, le=365, description="Number of past days to retrieve"),
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    """Retrieve recent attendance history for a specific employee."""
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
    """
    Manually create, update, or clear attendance records for an employee.
    If check_in and check_out are both None, the record is removed.
    """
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

    if log_data.check_in is None and log_data.check_out is None:
        if record:
            db.delete(record)
            db.commit()
            logger.info(f"Deleted attendance record for employee {log_data.employee_id} on {log_data.attendance_date}")
            return {
                "success": True,
                "message": f"Attendance record for {employee.name} on {log_data.attendance_date} has been cleared.",
            }
        else:
            return {
                "success": True,
                "message": "No attendance record existed for the specified date.",
            }

    if log_data.status:
        attendance_status = log_data.status
    elif log_data.check_in:
        from app.utils import compute_attendance_status
        attendance_status = compute_attendance_status(log_data.check_in)
    else:
        attendance_status = models.AttendanceStatus.PRESENT

    if record:
        record.check_in = log_data.check_in
        record.check_out = log_data.check_out
        record.status = models.AttendanceStatus(attendance_status)
        if log_data.notes is not None:
            record.notes = log_data.notes
        logger.info(f"Updated attendance record for employee {log_data.employee_id} on {log_data.attendance_date}")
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
        logger.info(f"Created manual attendance record for employee {log_data.employee_id} on {log_data.attendance_date}")

    db.commit()
    return {
        "success": True,
        "message": f"Attendance record for {employee.name} on {log_data.attendance_date} updated successfully.",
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
    """
    Get detailed attendance metrics for an individual employee, including:
    - Yearly summary (total present, late, absent, and percentage)
    - Monthly breakdown (month-by-month present, late, absent counts)
    - Raw attendance records for the selected month/year.
    """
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


# ── Monthly Analytics ─────────────────────────────────────────────────────────

@router.get(
    "/analytics",
    response_model=schemas.MonthlyAnalyticsResponse,
    summary="Monthly attendance analytics",
    description="Per-employee attendance summary for a given month and year.",
)
def get_monthly_analytics(
    month: int = Query(..., ge=1, le=12, description="Month (1-12)"),
    year: int = Query(..., ge=2020, le=2100, description="Year"),
    department: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    """Generate per-employee monthly attendance analytics."""
    from calendar import monthrange

    _, days_in_month = monthrange(year, month)
    start_date = date(year, month, 1)
    end_date = date(year, month, days_in_month)

    emp_query = db.query(models.Employee).filter(models.Employee.is_active == True)  # noqa: E712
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
                present_days=present_days,
                late_days=late_days,
                absent_days=absent_days,
                attendance_percentage=attendance_pct,
            )
        )

    # Sort by attendance percentage descending
    analytics.sort(key=lambda x: x.attendance_percentage, reverse=True)

    return schemas.MonthlyAnalyticsResponse(
        month=month,
        year=year,
        working_days=days_in_month,
        analytics=analytics,
    )


# ── CSV Export ────────────────────────────────────────────────────────────────

@router.get(
    "/export-csv",
    summary="Export attendance report as CSV",
    response_class=Response,
)
def export_csv(
    start_date: date = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: date = Query(..., description="End date (YYYY-MM-DD)"),
    employee_id: Optional[int] = Query(None),
    department: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    """Export attendance data as a downloadable CSV file."""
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
    start_date: date = Query(..., description="Start date (YYYY-MM-DD)"),
    end_date: date = Query(..., description="End date (YYYY-MM-DD)"),
    employee_id: Optional[int] = Query(None),
    department: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    """Export attendance data as a downloadable Excel (.xlsx) file."""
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

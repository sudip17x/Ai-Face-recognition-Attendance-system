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


# ── Helper ────────────────────────────────────────────────────────────────────

def get_employee_or_404(employee_id: int, db: Session) -> models.Employee:
    """Fetch employee by ID or raise 404."""
    emp = db.query(models.Employee).filter(models.Employee.id == employee_id).first()
    if not emp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee with ID {employee_id} not found.",
        )
    return emp


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.post(
    "/register",
    response_model=schemas.EmployeeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new employee",
    description=(
        "Create a new employee record. Optionally upload a face image to "
        "enable automatic facial recognition attendance marking."
    ),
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
    """Register a new employee with optional face image upload."""

    # Validate employee code format
    if not is_valid_employee_code(employee_code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Employee code must be 2-50 alphanumeric characters (hyphens/underscores allowed).",
        )

    # Check for duplicate employee code
    if db.query(models.Employee).filter(
        models.Employee.employee_code == employee_code.upper()
    ).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Employee code '{employee_code}' is already registered.",
        )

    # Check for duplicate email
    if db.query(models.Employee).filter(
        models.Employee.email == email.lower()
    ).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Email '{email}' is already registered.",
        )

    # Create employee record
    employee = models.Employee(
        employee_code=employee_code.upper(),
        name=name.strip(),
        email=email.lower().strip(),
        phone=phone,
        department=department,
        position=position,
    )
    db.add(employee)
    db.flush()  # Get the employee ID before committing

    # Process face image if provided
    if face_image and face_image.filename:
        try:
            image_path = await save_employee_image(face_image, employee.employee_code)
            employee.image_path = image_path

            # Generate face encoding
            encoding = encode_face_from_path(image_path)
            if encoding is not None:
                employee.face_encoding = serialize_encoding(encoding)
                employee.face_registered = True
                logger.info(f"Face encoding generated for employee: {employee.employee_code}")
            else:
                logger.warning(
                    f"No face detected in image for employee {employee.employee_code}. "
                    "Image saved but encoding not generated."
                )
        except HTTPException:
            db.rollback()
            raise
        except Exception as exc:
            db.rollback()
            logger.error(f"Face processing error: {exc}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Employee created but face processing failed. Please update the face image.",
            )

    db.commit()
    db.refresh(employee)

    logger.info(
        f"Employee registered: {employee.employee_code} - {employee.name} "
        f"(face_registered={employee.face_registered})"
    )
    return employee


@router.get(
    "/",
    response_model=schemas.EmployeeListResponse,
    summary="List all employees",
)
def list_employees(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(50, ge=1, le=200, description="Max records to return"),
    department: Optional[str] = Query(None, description="Filter by department"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    search: Optional[str] = Query(None, description="Search by name, email, or code"),
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    """Retrieve a paginated list of employees with optional filters."""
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
    """Retrieve a single employee's details."""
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
    """Update an employee's profile information."""
    employee = get_employee_or_404(employee_id, db)

    update_dict = update_data.model_dump(exclude_unset=True)

    # Check email uniqueness if being changed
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
    logger.info(f"Employee {employee_id} updated by admin.")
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
    """
    Soft-delete an employee by setting is_active=False.
    Attendance history is preserved. Use DELETE /employees/{id}/hard to permanently delete.
    """
    employee = get_employee_or_404(employee_id, db)
    employee.is_active = False
    db.commit()
    logger.info(f"Employee {employee_id} ({employee.name}) deactivated.")
    return {
        "success": True,
        "message": f"Employee '{employee.name}' ({employee.employee_code}) has been deactivated.",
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
    """
    Permanently delete an employee from the database, cascading deletion to all
    attendance records. Also deletes their face photo from the storage disk.
    """
    import os
    employee = get_employee_or_404(employee_id, db)
    
    name = employee.name
    code = employee.employee_code
    
    if employee.image_path and os.path.exists(employee.image_path):
        try:
            os.remove(employee.image_path)
            logger.info(f"Deleted face image from disk: {employee.image_path}")
        except Exception as e:
            logger.error(f"Failed to delete face image file {employee.image_path}: {e}")

    db.delete(employee)
    db.commit()
    
    logger.info(f"Employee {employee_id} ({name}) permanently deleted.")
    return {
        "success": True,
        "message": f"Employee '{name}' ({code}) has been permanently deleted.",
    }


@router.post(
    "/{employee_id}/update-face",
    response_model=schemas.FaceRegistrationResponse,
    summary="Update employee face image",
    description="Upload a new face image and regenerate the face encoding for an existing employee.",
)
async def update_employee_face(
    employee_id: int,
    face_image: UploadFile = File(..., description="New face image (JPEG/PNG)"),
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_current_admin),
):
    """Re-register an employee's face with a new image."""
    employee = get_employee_or_404(employee_id, db)

    # Save new image
    image_path = await save_employee_image(face_image, employee.employee_code)

    # Generate encoding
    encoding = encode_face_from_path(image_path)
    if encoding is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "No face detected in the uploaded image. "
                "Please use a clear, well-lit frontal face photo."
            ),
        )

    employee.image_path = image_path
    employee.face_encoding = serialize_encoding(encoding)
    employee.face_registered = True
    db.commit()

    logger.info(f"Face updated for employee {employee_id} ({employee.name}).")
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
    """Look up an employee by their unique employee code."""
    employee = db.query(models.Employee).filter(
        models.Employee.employee_code == employee_code.upper()
    ).first()
    if not employee:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee with code '{employee_code}' not found.",
        )
    return employee

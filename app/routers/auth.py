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
    description=(
        "Authenticate with username and password. "
        "Returns a JWT Bearer token valid for the configured duration."
    ),
)
def admin_login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """Login endpoint compatible with OAuth2 password flow (Swagger UI auto-populates)."""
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
    """Return the currently authenticated admin's profile."""
    return current_admin


@router.post(
    "/admins",
    response_model=schemas.AdminResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new admin account",
    description="Superadmin only. Creates a new admin user.",
)
def create_admin(
    admin_data: schemas.AdminCreate,
    db: Session = Depends(get_db),
    _: models.Admin = Depends(get_superadmin),
):
    """Create an additional admin account (requires superadmin privileges)."""
    # Check for duplicate username
    if db.query(models.Admin).filter(
        models.Admin.username == admin_data.username
    ).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Username '{admin_data.username}' is already taken.",
        )

    # Check for duplicate email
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

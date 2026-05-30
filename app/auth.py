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

# ── OAuth2 Token Scheme ───────────────────────────────────────────────────────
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
    """
    Create a signed JWT access token.

    Args:
        data: Payload dict to encode (must include 'sub' field).
        expires_delta: Optional custom expiry; defaults to settings value.

    Returns:
        Encoded JWT string.
    """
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
    """
    Decode and validate a JWT token.

    Raises:
        HTTPException 401 if invalid or expired.
    """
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
    """
    FastAPI dependency: Extract and validate the JWT, return the Admin object.
    Raises 401 if token is invalid or admin does not exist.
    """
    payload = decode_token(token)
    username: str = payload.get("sub")

    admin = db.query(models.Admin).filter(
        models.Admin.username == username,
        models.Admin.is_active == True,  # noqa: E712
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
    """
    Verify admin credentials.

    Returns:
        Admin object if credentials are valid, None otherwise.
    """
    admin = db.query(models.Admin).filter(
        models.Admin.username == username,
        models.Admin.is_active == True,  # noqa: E712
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
    """
    Create the default admin account on first startup if it doesn't exist.
    Should be called during application startup.
    """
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
            f"[OK] Default admin created - username: '{settings.admin_username}'. "
            "Please change the password after first login."
        )
    else:
        logger.info(f"Admin '{settings.admin_username}' already exists. Skipping seed.")

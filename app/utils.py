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
    """
    Validate and save an uploaded employee face image.

    Args:
        file: FastAPI UploadFile object.
        employee_code: Unique employee identifier for filename.

    Returns:
        Relative path to the saved image.

    Raises:
        HTTPException 400 on invalid file type or size.
    """
    # Validate content type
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
            detail=f"Image too large ({size_mb:.1f} MB). Maximum allowed: {MAX_IMAGE_SIZE_MB} MB.",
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

    # Convert to RGB and resize if needed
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
    """
    Decode a base64 image string (with or without data URI prefix) into a numpy RGB array.

    Args:
        image_base64: Base64 string, optionally prefixed with 'data:image/...;base64,'.

    Returns:
        numpy array in RGB format (H, W, 3).

    Raises:
        HTTPException 400 if decoding fails.
    """
    try:
        # Strip data URI prefix if present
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
    """
    Determine attendance status based on check-in time vs. work start time.

    Returns:
        'Present' or 'Late'
    """
    from datetime import time as dtime
    h, m = map(int, settings.work_start_time.split(":"))
    work_start = dtime(h, m)

    # Add late threshold
    from datetime import timedelta
    from datetime import datetime as dt
    late_cutoff = (
        dt.combine(date.today(), work_start)
        + timedelta(minutes=settings.late_threshold_minutes)
    ).time()

    # Convert to server's local timezone to get correct local time if timezone-aware
    local_checkin = check_in_time.astimezone() if check_in_time.tzinfo else check_in_time
    checkin_time = local_checkin.time()
    if checkin_time <= late_cutoff:
        return "Present"
    return "Late"


# ── CSV / Excel Export ────────────────────────────────────────────────────────

def generate_attendance_csv(records: List[dict]) -> bytes:
    """
    Convert attendance records to a CSV byte string.

    Args:
        records: List of attendance dicts with employee info.

    Returns:
        CSV content as bytes.
    """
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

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
    """
    Generate a 128-dimensional face encoding from a saved image file.

    Args:
        image_path: Absolute or relative path to the image.

    Returns:
        numpy ndarray of shape (128,) if a face is found, else None.
    """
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
                f"Multiple faces detected in {image_path}. "
                "Using the first (largest) face."
            )

        return encodings[0]

    except Exception as exc:
        logger.error(f"Error encoding face from {image_path}: {exc}")
        return None


def encode_face_from_array(image_array: np.ndarray) -> Optional[np.ndarray]:
    """
    Generate a face encoding from a numpy RGB image array.

    Args:
        image_array: numpy array in RGB format (H, W, 3).

    Returns:
        numpy ndarray of shape (128,) if a face is found, else None.
    """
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
    """
    Compare an unknown face encoding against a list of known encodings.

    Args:
        unknown_encoding: Encoding of the face to identify.
        known_encodings: List of registered employee face encodings.
        known_ids: Corresponding employee IDs for each encoding.
        tolerance: Match threshold (lower = stricter). Defaults to settings value.

    Returns:
        Tuple of (matched_employee_id, confidence_score).
        employee_id is None if no match found.
    """
    try:
        import face_recognition as fr
    except ImportError:
        logger.error("face_recognition library not installed.")
        return None, 0.0

    if not known_encodings:
        return None, 0.0

    tol = tolerance or settings.face_tolerance

    # Compute Euclidean distances to all known faces
    face_distances = fr.face_distance(known_encodings, unknown_encoding)
    best_match_idx = int(np.argmin(face_distances))
    best_distance = float(face_distances[best_match_idx])

    # Convert distance to confidence score (0–1, higher = more confident)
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
            f"No face match found. Best distance={best_distance:.4f} "
            f"(tolerance={tol})"
        )
        return None, confidence_score


def recognize_from_base64(
    image_base64: str,
    known_encodings: List[np.ndarray],
    known_ids: List[int],
    tolerance: float = None,
) -> Dict[str, Any]:
    """
    Full pipeline: decode base64 image → extract face → match against known faces.

    Args:
        image_base64: Base64-encoded image from camera/client.
        known_encodings: List of registered employee encodings.
        known_ids: Corresponding employee IDs.
        tolerance: Optional override for match tolerance.

    Returns:
        Dict with keys: success, employee_id, confidence_score, message, face_detected.
    """
    result = {
        "success": False,
        "employee_id": None,
        "confidence_score": 0.0,
        "face_detected": False,
        "message": "",
    }

    # Step 1: Decode image
    try:
        image_array = decode_base64_image(image_base64)
    except Exception as exc:
        result["message"] = f"Image decode failed: {exc}"
        return result

    # Step 2: Encode the face
    unknown_encoding = encode_face_from_array(image_array)
    if unknown_encoding is None:
        result["message"] = "No face detected in the provided image. Please ensure good lighting and face is clearly visible."
        return result

    result["face_detected"] = True

    # Step 3: Match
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
            f"Face not recognized (confidence: {confidence:.1%}). "
            "Employee may not be registered or image quality is too low."
        )

    return result


# ── Camera Utilities ──────────────────────────────────────────────────────────

def capture_face_from_camera(
    camera_index: int = 0,
    display: bool = True,
    save_path: Optional[str] = None,
) -> Optional[np.ndarray]:
    """
    Capture a single frame from a webcam with face detection overlay.

    Args:
        camera_index: Device index (default 0).
        display: Show a preview window (press SPACE to capture, ESC to cancel).
        save_path: Optional path to save the captured frame.

    Returns:
        numpy RGB array of the captured frame, or None if cancelled.
    """
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        logger.error(f"Could not open camera at index {camera_index}.")
        return None

    captured_frame = None
    logger.info("Camera opened. Press SPACE to capture, ESC to cancel.")

    # Load face detector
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

            # Detect faces for preview overlay
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=5)

            face_count = len(faces)
            for (x, y, w, h) in faces:
                cv2.rectangle(display_frame, (x, y), (x + w, y + h), (0, 255, 0), 2)

            # Overlay instructions
            cv2.putText(
                display_frame,
                f"Faces: {face_count} | SPACE=Capture  ESC=Cancel",
                (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2,
            )

            if display:
                cv2.imshow("Face Capture — AI Attendance System", display_frame)

            key = cv2.waitKey(1) & 0xFF
            if key == 32:  # SPACE
                if face_count == 0:
                    logger.warning("No face in frame. Please position yourself in front of the camera.")
                    continue
                captured_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                logger.info("Frame captured successfully.")
                break
            elif key == 27:  # ESC
                logger.info("Camera capture cancelled by user.")
                break

    finally:
        cap.release()
        if display:
            cv2.destroyAllWindows()

    if captured_frame is not None and save_path:
        bgr = cv2.cvtColor(captured_frame, cv2.COLOR_RGB2BGR)
        cv2.imwrite(save_path, bgr)
        logger.info(f"Captured frame saved to: {save_path}")

    return captured_frame


def get_camera_frame_base64(camera_index: int = 0) -> Optional[str]:
    """
    Capture a single frame from camera and return it as base64 JPEG string.
    Useful for testing the /attendance/mark endpoint.

    Returns:
        Base64 JPEG string or None on failure.
    """
    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        return None

    try:
        # Read a few frames to let camera auto-adjust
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
    """Return a list of available camera device indices."""
    available = []
    for i in range(max_index):
        cap = cv2.VideoCapture(i)
        if cap.isOpened():
            available.append(i)
            cap.release()
    return available

"""
AI Face Recognition Attendance System
Camera Test & Attendance Marking Utility Script

Run from project root:
    python scripts/camera_test.py --mode capture
    python scripts/camera_test.py --mode mark
    python scripts/camera_test.py --mode list
"""

import sys
import os
import argparse
import base64
import json

# Add project root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def list_cameras():
    """List all available camera devices."""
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
    """
    Capture a frame from camera and return base64-encoded JPEG.
    Opens a preview window — press SPACE to capture, ESC to cancel.
    """
    try:
        from app.recognition import capture_face_from_camera
        import cv2
        import numpy as np

        frame = capture_face_from_camera(
            camera_index=camera_index,
            display=True,
            save_path=save_path,
        )

        if frame is None:
            print("❌ No frame captured.")
            return None

        # Convert to base64
        img_bgr = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        _, buffer = cv2.imencode(".jpg", img_bgr)
        b64 = base64.b64encode(buffer.tobytes()).decode("utf-8")
        return f"data:image/jpeg;base64,{b64}"

    except Exception as e:
        print(f"Error capturing image: {e}")
        return None


def mark_attendance_via_api(base_url: str = "http://127.0.0.1:8000", camera_index: int = 0):
    """
    Capture face from camera and send to the attendance marking API.
    Requires the FastAPI server to be running.
    """
    try:
        import requests

        print(f"📸 Capturing from camera {camera_index}...")
        print("   Press SPACE to capture | ESC to cancel")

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
            print(f"   Employee : {result.get('employee_name', 'N/A')}")
            print(f"   Code     : {result.get('employee_code', 'N/A')}")
            print(f"   Action   : {result.get('action', 'N/A')}")
            print(f"   Status   : {result.get('status', 'N/A')}")
            print(f"   Confidence: {result.get('confidence_score', 0):.1%}")
        else:
            print(f"❌ {result.get('message', 'Unknown error')}")
        print("=" * 50)

    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to API. Ensure the server is running: uvicorn app.main:app --reload")
    except Exception as e:
        print(f"Error: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="AI Face Recognition Attendance System — Camera Utility"
    )
    parser.add_argument(
        "--mode",
        choices=["list", "capture", "mark"],
        default="list",
        help=(
            "list: show available cameras | "
            "capture: capture and save a frame | "
            "mark: capture and mark attendance via API"
        ),
    )
    parser.add_argument("--camera", type=int, default=0, help="Camera device index (default: 0)")
    parser.add_argument("--save", type=str, default=None, help="Path to save captured image")
    parser.add_argument("--url", type=str, default="http://127.0.0.1:8000", help="API base URL")

    args = parser.parse_args()

    print("\n🤖 AI Face Recognition Attendance System — Camera Utility")
    print("-" * 55)

    if args.mode == "list":
        list_cameras()

    elif args.mode == "capture":
        save_path = args.save or f"captured_frame_cam{args.camera}.jpg"
        print(f"📸 Capturing from camera {args.camera}...")
        print("   Press SPACE to capture | ESC to cancel")
        b64 = capture_and_encode(args.camera, save_path=save_path)
        if b64:
            print(f"✅ Frame captured and saved to: {save_path}")
            print(f"   Base64 length: {len(b64)} chars")

    elif args.mode == "mark":
        mark_attendance_via_api(args.url, args.camera)


if __name__ == "__main__":
    main()

"""
AI Face Recognition Attendance System
Admin Seeding / Database Management Script

Usage:
    python scripts/db_seed.py           # Seed default admin
    python scripts/db_seed.py --reset   # Drop and recreate all tables (WARNING: data loss)
"""

import sys
import os
import argparse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def seed():
    """Seed the default admin and verify database tables."""
    from app.database import engine, SessionLocal, check_db_connection, Base
    from app.auth import seed_default_admin
    import app.models  # noqa: F401 — ensure models are registered

    print("\n🗄️  AI Attendance System — Database Setup")
    print("-" * 45)

    if not check_db_connection():
        print("❌ Cannot connect to database. Check your .env DATABASE_URL.")
        sys.exit(1)

    print("✅ Database connected.")

    # Create tables
    Base.metadata.create_all(bind=engine)
    print("✅ All tables created/verified.")

    # Seed default admin
    db = SessionLocal()
    try:
        seed_default_admin(db)
        print("✅ Default admin seeded.")
    finally:
        db.close()

    print("\n✨ Setup complete! Run: uvicorn app.main:app --reload")


def reset():
    """Drop all tables and recreate them. WARNING: all data will be lost."""
    from app.database import engine, Base
    import app.models  # noqa: F401

    confirm = input(
        "\n⚠️  WARNING: This will DROP ALL TABLES and delete all data.\n"
        "Type 'yes' to confirm: "
    )
    if confirm.strip().lower() != "yes":
        print("❌ Reset cancelled.")
        return

    print("🗑️  Dropping all tables...")
    Base.metadata.drop_all(bind=engine)
    print("✅ All tables dropped.")

    print("🔨 Recreating tables...")
    Base.metadata.create_all(bind=engine)
    print("✅ Tables recreated.")

    seed()


def main():
    parser = argparse.ArgumentParser(description="Database management for AI Attendance System")
    parser.add_argument("--reset", action="store_true", help="Drop and recreate all tables (DATA LOSS)")
    args = parser.parse_args()

    if args.reset:
        reset()
    else:
        seed()


if __name__ == "__main__":
    main()

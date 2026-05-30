-- ─────────────────────────────────────────────────────────
-- AI Face Recognition Attendance System
-- MySQL Initialization Script
-- Runs automatically on first docker-compose up
-- ─────────────────────────────────────────────────────────

CREATE DATABASE IF NOT EXISTS attendance_system
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE attendance_system;

-- SQLAlchemy creates tables via ORM on startup.
-- This file is a placeholder for any seed data or stored procedures.

-- Optional: Create a read-only reporting user
-- CREATE USER IF NOT EXISTS 'reporter'@'%' IDENTIFIED BY 'reporter_password';
-- GRANT SELECT ON attendance_system.* TO 'reporter'@'%';
-- FLUSH PRIVILEGES;

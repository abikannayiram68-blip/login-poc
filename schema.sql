-- =============================================
--  NexAuth — MySQL Database Schema
-- =============================================

-- 1. Create the database
CREATE DATABASE IF NOT EXISTS nexauth
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE nexauth;

-- 2. Users table
CREATE TABLE IF NOT EXISTS users (
  id          INT            UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  name        VARCHAR(120)   NOT NULL,
  email       VARCHAR(255)   NOT NULL UNIQUE,
  password    VARCHAR(255)   NOT NULL,          -- bcrypt hash
  created_at  DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Useful indexes
CREATE INDEX idx_email ON users (email);

-- 4. (Optional) seed a test user — password is "Test@1234"
-- INSERT INTO users (name, email, password) VALUES (
--   'Test User',
--   'test@example.com',
--   '$2b$12$exampleHashHere'
-- );

-- =============================================
--  Sample queries used by the Flask API
-- =============================================

-- Register
-- INSERT INTO users (name, email, password) VALUES (?, ?, ?);

-- Login
-- SELECT * FROM users WHERE email = ?;

-- Get user
-- SELECT id, name, email, created_at FROM users WHERE id = ?;

-- Update user (name only)
-- UPDATE users SET name=? WHERE id=?;

-- Update user (name + password)
-- UPDATE users SET name=?, password=? WHERE id=?;

-- Delete user
-- DELETE FROM users WHERE id=?;

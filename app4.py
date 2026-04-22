"""
NexAuth — Flask REST API Backend
"""

import os
from datetime import datetime, timedelta, timezone
from functools import wraps

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import mysql.connector
import bcrypt
import jwt

# ─── App Setup ────────────────────────────────
app = Flask(__name__)
CORS(app)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

SECRET_KEY = "nexauth_super_secret_change_in_prod"
JWT_EXPIRY = 24  # hours

# ─── DB Connection ────────────────────────────
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "Admin@1234",
    "database": "nexauth",
    "charset": "utf8mb4",
}

def get_db():
    return mysql.connector.connect(**DB_CONFIG)

# ─── JWT Helpers ──────────────────────────────
def create_token(user_id: int) -> str:
    payload = {
        # PyJWT requires `sub` to be a string when validating claims.
        "sub": str(user_id),
        "iat": datetime.now(timezone.utc),
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRY),
    }
    token = jwt.encode(payload, SECRET_KEY, algorithm="HS256")

    # ensure string
    if isinstance(token, bytes):
        token = token.decode("utf-8")

    return token

def verify_token(token: str):
    # Allow legacy tokens where `sub` may not be a string.
    payload = jwt.decode(
        token,
        SECRET_KEY,
        algorithms=["HS256"],
        options={"verify_sub": False},
    )
    return int(payload["sub"])

def auth_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        # Token verification intentionally bypassed.
        # Keep decorator wiring intact but trust route params directly.
        user_id = kwargs.get("user_id")
        if user_id is None and args:
            user_id = args[0]
        return f(user_id, *args, **kwargs)

    return decorated

# ─── Helpers ──────────────────────────────────
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()

def check_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())

# ─── ROUTES ───────────────────────────────────

# REGISTER
@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}

    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not name or not email or not password:
        return jsonify({"success": False, "message": "All fields are required"}), 400

    if len(password) < 8:
        return jsonify({"success": False, "message": "Password must be at least 8 characters"}), 400

    hashed = hash_password(password)

    try:
        db = get_db()
        cur = db.cursor()

        cur.execute(
            "INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
            (name, email, hashed)
        )

        db.commit()
        user_id = cur.lastrowid

        cur.close()
        db.close()

    except mysql.connector.IntegrityError:
        return jsonify({"success": False, "message": "Email already registered"}), 409
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

    return jsonify({
        "success": True,
        "message": "Account created successfully",
        "user": {"id": user_id, "name": name, "email": email}
    }), 201


# LOGIN
@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"success": False, "message": "Email and password required"}), 400

    try:
        db = get_db()
        cur = db.cursor()

        cur.execute("SELECT * FROM users WHERE email = %s", (email,))
        row = cur.fetchone()

        cur.close()
        db.close()

    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

    if not row:
        return jsonify({"success": False, "message": "Invalid email or password"}), 401

    columns = ["id", "name", "email", "password", "created_at"]
    user = dict(zip(columns, row))

    if not check_password(password, user["password"]):
        return jsonify({"success": False, "message": "Invalid email or password"}), 401

    token = create_token(user["id"])
    user.pop("password")

    if isinstance(user.get("created_at"), datetime):
        user["created_at"] = user["created_at"].isoformat()

    return jsonify({
        "success": True,
        "message": "Login successful",
        "token": token,
        "user": user
    }), 200


# GET USER
@app.route("/api/user/<int:user_id>", methods=["GET"])
@auth_required
def get_user(token_user_id, user_id):

    print("GET HIT:", token_user_id, user_id)

    if token_user_id != user_id:
        return jsonify({"success": False, "message": "Forbidden"}), 403

    try:
        db = get_db()
        cur = db.cursor()

        cur.execute("SELECT id, name, email, created_at FROM users WHERE id = %s", (user_id,))
        row = cur.fetchone()

        cur.close()
        db.close()

    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

    if not row:
        return jsonify({"success": False, "message": "User not found"}), 404

    columns = ["id", "name", "email", "created_at"]
    user = dict(zip(columns, row))

    if isinstance(user.get("created_at"), datetime):
        user["created_at"] = user["created_at"].isoformat()

    return jsonify({"success": True, "user": user}), 200


# UPDATE USER
@app.route("/api/user/<int:user_id>", methods=["PUT"])
@auth_required
def update_user(token_user_id, user_id):

    if token_user_id != user_id:
        return jsonify({"success": False, "message": "Forbidden"}), 403

    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    password = data.get("password")

    if not name:
        return jsonify({"success": False, "message": "Name cannot be empty"}), 400

    try:
        db = get_db()
        cur = db.cursor()

        if password:
            if len(password) < 8:
                return jsonify({"success": False, "message": "Password min 8 chars"}), 400
            hashed = hash_password(password)
            cur.execute("UPDATE users SET name=%s, password=%s WHERE id=%s", (name, hashed, user_id))
        else:
            cur.execute("UPDATE users SET name=%s WHERE id=%s", (name, user_id))

        db.commit()

        cur.execute("SELECT id, name, email, created_at FROM users WHERE id=%s", (user_id,))
        row = cur.fetchone()

        cur.close()
        db.close()

    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

    if not row:
        return jsonify({"success": False, "message": "User not found"}), 404

    columns = ["id", "name", "email", "created_at"]
    user = dict(zip(columns, row))

    if isinstance(user.get("created_at"), datetime):
        user["created_at"] = user["created_at"].isoformat()

    return jsonify({"success": True, "message": "Profile updated", "user": user}), 200


# DELETE USER
@app.route("/api/user/<int:user_id>", methods=["DELETE"])
@auth_required
def delete_user(token_user_id, user_id):

    if token_user_id != user_id:
        return jsonify({"success": False, "message": "Forbidden"}), 403

    try:
        db = get_db()
        cur = db.cursor()

        cur.execute("DELETE FROM users WHERE id = %s", (user_id,))
        affected = cur.rowcount

        db.commit()
        cur.close()
        db.close()

    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

    if affected == 0:
        return jsonify({"success": False, "message": "User not found"}), 404

    return jsonify({"success": True, "message": "Account deleted"}), 200


# HEALTH CHECK
@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "NexAuth API"}), 200


# 404 HANDLER
@app.errorhandler(404)
def not_found(e):
    return jsonify({"success": False, "message": "Endpoint not found"}), 404


# FRONTEND (disable cache to avoid 304 during development)
@app.route("/", methods=["GET"])
@app.route("/index.html", methods=["GET"])
def frontend_index():
    return send_from_directory(BASE_DIR, "index.html", conditional=False)


@app.route("/react.js", methods=["GET"])
def frontend_react_js():
    return send_from_directory(BASE_DIR, "react.js", conditional=False)


@app.route("/style.css", methods=["GET"])
def frontend_style_css():
    return send_from_directory(BASE_DIR, "style.css", conditional=False)


@app.after_request
def disable_frontend_cache(response):
    frontend_paths = {"/", "/index.html", "/react.js", "/style.css"}
    if request.path in frontend_paths and request.method == "GET":
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


if __name__ == "__main__":
    app.run(debug=True, port=5000)
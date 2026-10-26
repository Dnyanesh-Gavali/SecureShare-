
import os
from datetime import timedelta

from dotenv import load_dotenv
from flask import Flask, jsonify, request, session,render_template
from mysql.connector import Error
from werkzeug.security import check_password_hash

from db import get_connection

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY")

if not app.secret_key:
    raise RuntimeError("Add FLASK_SECRET_KEY to your .env file")

app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=2)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"


@app.route("/")
def home():
    # Only show dashboard if logged in, otherwise route to login
    if "user_id" not in session:
        return render_template("login.html")
    return render_template("index.html")

@app.route("/login")
def login_page():
    return render_template("login.html")

@app.route("/register")
def register_page():
    return render_template("register.html")

@app.route("/api/health")
def health():
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT DATABASE(), VERSION()")
        db_name, mysql_version = cursor.fetchone()

        return jsonify({
            "status": "success",
            "database": db_name,
            "mysql_version": mysql_version
        })

    except Error:
        app.logger.exception("Database health check failed")
        return jsonify({
            "status": "error",
            "message": "Database connection failed"
        }), 500

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()


@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    email = data.get("email", "")
    password = data.get("password", "")

    if not isinstance(email, str) or not isinstance(password, str):
        return jsonify({
            "status": "error",
            "message": "Invalid input"
        }), 400

    email = email.strip().lower()

    if not email or not password:
        return jsonify({
            "status": "error",
            "message": "Email and password are required"
        }), 400

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT user_id, full_name, email, password_hash,
                   department_id, status, clearance_level
            FROM users
            WHERE email = %s
            LIMIT 1
            """,
            (email,)
        )

        user = cursor.fetchone()

        if (
            user is None
            or user["status"].lower() != "active"
            or not check_password_hash(user["password_hash"], password)
        ):
            return jsonify({
                "status": "error",
                "message": "Invalid email or password"
            }), 401

        session.clear()
        session["user_id"] = user["user_id"]
        session.permanent = True

        return jsonify({
            "status": "success",
            "message": "Login successful",
            "user": {
                "user_id": user["user_id"],
                "full_name": user["full_name"],
                "email": user["email"],
                "department_id": user["department_id"],
                "clearance_level": user["clearance_level"]
            }
        }), 200

    except Error:
        app.logger.exception("Login database operation failed")
        return jsonify({
            "status": "error",
            "message": "Unable to process login"
        }), 500

    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


@app.route("/api/me", methods=["GET"])
def current_user():
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify({
            "status": "error",
            "message": "Authentication required"
        }), 401

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT user_id, full_name, email, department_id,
                   clearance_level, status
            FROM users
            WHERE user_id = %s
            """,
            (user_id,)
        )

        user = cursor.fetchone()

        if user is None or user["status"].lower() != "active":
            session.clear()
            return jsonify({
                "status": "error",
                "message": "Session is no longer valid"
            }), 401

        return jsonify({
            "status": "success",
            "user": user
        }), 200

    except Error:
        app.logger.exception("Current user lookup failed")
        return jsonify({
            "status": "error",
            "message": "Unable to retrieve user"
        }), 500

    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()

    return jsonify({
        "status": "success",
        "message": "Logged out successfully"
    }), 200


def is_admin(cursor, user_id):
    cursor.execute(
        """
        SELECT 1
        FROM user_roles ur
        JOIN roles r ON r.role_id = ur.role_id
        JOIN users u ON u.user_id = ur.user_id
        WHERE ur.user_id = %s
          AND r.role_name = 'ADMIN'
          AND u.status = 'ACTIVE'
        LIMIT 1
        """,
        (user_id,)
    )

    return cursor.fetchone() is not None


def log_policy_action(cursor, actor_id, action, result, details):
    cursor.execute(
        """
        INSERT INTO audit_logs (actor_id, file_id, action, result, details)
        VALUES (%s, NULL, %s, %s, %s)
        """,
        (actor_id, action, result, details)
    )


@app.route("/api/mac/policies", methods=["GET"])
def list_mac_policies():
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify({
            "status": "error",
            "message": "Authentication required"
        }), 401

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        if not is_admin(cursor, user_id):
            return jsonify({
                "status": "error",
                "message": "Administrator access required"
            }), 403

        cursor.execute(
            """
            SELECT p.policy_id,
                   p.file_department_id,
                   fd.department_name AS file_department,
                   p.blocked_department_id,
                   bd.department_name AS blocked_department,
                   p.reason,
                   p.created_at
            FROM department_policies p
            JOIN departments fd
              ON fd.department_id = p.file_department_id
            JOIN departments bd
              ON bd.department_id = p.blocked_department_id
            ORDER BY p.policy_id
            """
        )

        return jsonify({
            "status": "success",
            "policies": cursor.fetchall()
        }), 200

    except Error:
        app.logger.exception("Failed to list MAC policies")
        return jsonify({
            "status": "error",
            "message": "Could not retrieve MAC policies"
        }), 500

    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


@app.route("/api/mac/policies", methods=["POST"])
def create_mac_policy():
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify({
            "status": "error",
            "message": "Authentication required"
        }), 401

    data = request.get_json(silent=True) or {}

    try:
        file_department_id = int(data.get("file_department_id"))
        blocked_department_id = int(data.get("blocked_department_id"))
    except (TypeError, ValueError):
        return jsonify({
            "status": "error",
            "message": "Valid department IDs are required"
        }), 400

    reason = data.get("reason", "")

    if not isinstance(reason, str) or not reason.strip():
        return jsonify({
            "status": "error",
            "message": "A reason is required"
        }), 400

    reason = reason.strip()

    if len(reason) > 500:
        return jsonify({
            "status": "error",
            "message": "Reason must be at most 500 characters"
        }), 400

    if file_department_id == blocked_department_id:
        return jsonify({
            "status": "error",
            "message": "A department cannot block itself"
        }), 400

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        if not is_admin(cursor, user_id):
            return jsonify({
                "status": "error",
                "message": "Administrator access required"
            }), 403

        cursor.execute(
            """
            SELECT department_id
            FROM departments
            WHERE department_id IN (%s, %s)
            """,
            (file_department_id, blocked_department_id)
        )

        existing_ids = {
            row["department_id"] for row in cursor.fetchall()
        }

        if existing_ids != {file_department_id, blocked_department_id}:
            return jsonify({
                "status": "error",
                "message": "One or both departments do not exist"
            }), 404

        cursor.execute(
            """
            SELECT policy_id
            FROM department_policies
            WHERE file_department_id = %s
              AND blocked_department_id = %s
            """,
            (file_department_id, blocked_department_id)
        )

        if cursor.fetchone():
            return jsonify({
                "status": "error",
                "message": "This MAC policy already exists"
            }), 409

        cursor.execute(
            """
            INSERT INTO department_policies
                (file_department_id, blocked_department_id, reason)
            VALUES (%s, %s, %s)
            """,
            (file_department_id, blocked_department_id, reason)
        )

        policy_id = cursor.lastrowid

        log_policy_action(
            cursor,
            user_id,
            "MAC_POLICY_CREATED",
            "SUCCESS",
            f"Policy {policy_id}: files department "
            f"{file_department_id}; blocked department "
            f"{blocked_department_id}; reason: {reason}"
        )

        conn.commit()

        return jsonify({
            "status": "success",
            "message": "MAC policy created",
            "policy_id": policy_id
        }), 201

    except Error:
        if conn is not None:
            conn.rollback()

        app.logger.exception("Failed to create MAC policy")
        return jsonify({
            "status": "error",
            "message": "Could not create MAC policy"
        }), 500

    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


@app.route("/api/mac/policies/<int:policy_id>", methods=["DELETE"])
def delete_mac_policy(policy_id):
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify({
            "status": "error",
            "message": "Authentication required"
        }), 401

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        if not is_admin(cursor, user_id):
            return jsonify({
                "status": "error",
                "message": "Administrator access required"
            }), 403

        cursor.execute(
            """
            SELECT policy_id, file_department_id,
                   blocked_department_id, reason
            FROM department_policies
            WHERE policy_id = %s
            """,
            (policy_id,)
        )

        policy = cursor.fetchone()

        if policy is None:
            return jsonify({
                "status": "error",
                "message": "MAC policy not found"
            }), 404

        cursor.execute(
            "DELETE FROM department_policies WHERE policy_id = %s",
            (policy_id,)
        )

        log_policy_action(
            cursor,
            user_id,
            "MAC_POLICY_DELETED",
            "SUCCESS",
            f"Deleted policy {policy_id}: files department "
            f"{policy['file_department_id']}; blocked department "
            f"{policy['blocked_department_id']}"
        )

        conn.commit()

        return jsonify({
            "status": "success",
            "message": "MAC policy deleted"
        }), 200

    except Error:
        if conn is not None:
            conn.rollback()

        app.logger.exception("Failed to delete MAC policy")
        return jsonify({
            "status": "error",
            "message": "Could not delete MAC policy"
        }), 500

    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


if __name__ == "__main__":
    app.run(debug=True)


import os
from datetime import timedelta

from dotenv import load_dotenv
from flask import Flask, jsonify, request, session, render_template
from mysql.connector import Error
from werkzeug.security import check_password_hash
from datetime import datetime, timedelta
from pathlib import Path
from flask import send_file
import hashlib
from pathlib import Path
from werkzeug.utils import secure_filename
from flask import send_from_directory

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

@app.route("/login")
def login_page():
    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return render_template("login.html")

    return render_template("index.html")



@app.route("/api/files/<int:file_id>/permissions", methods=["GET"])
def list_file_permissions(file_id):
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify({"status": "error", "message": "Authentication required"}), 401

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT owner_id FROM files WHERE file_id = %s",
            (file_id,)
        )
        file_record = cursor.fetchone()

        if file_record is None:
            return jsonify({"status": "error", "message": "File not found"}), 404

        if user_id != file_record["owner_id"] and not is_admin(cursor, user_id):
            return jsonify({"status": "error", "message": "Only the file owner or an administrator can manage permissions"}), 403

        cursor.execute(
            """
            SELECT p.permission_id, p.file_id, p.grantee_user_id,
                   u.full_name AS grantee_name, u.email AS grantee_email,
                   p.permission_type, p.granted_by, p.granted_at, p.expires_at
            FROM file_permissions p
            JOIN users u ON u.user_id = p.grantee_user_id
            WHERE p.file_id = %s
            ORDER BY p.permission_id
            """,
            (file_id,)
        )

        return jsonify({
            "status": "success",
            "permissions": cursor.fetchall()
        }), 200

    except Error:
        app.logger.exception("Failed to list file permissions")
        return jsonify({"status": "error", "message": "Could not retrieve permissions"}), 500

    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


@app.route("/api/files/<int:file_id>/permissions", methods=["POST"])
def grant_file_permission(file_id):
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify({"status": "error", "message": "Authentication required"}), 401

    data = request.get_json(silent=True) or {}
    email = data.get("email", "")
    permission_type = data.get("permission_type", "")
    expires_at = data.get("expires_at")

    if not isinstance(email, str) or not isinstance(permission_type, str):
        return jsonify({"status": "error", "message": "Invalid input"}), 400

    email = email.strip().lower()
    permission_type = permission_type.strip().upper()

    if not email or permission_type not in {"VIEW", "DOWNLOAD", "EDIT", "SHARE"}:
        return jsonify({"status": "error", "message": "Enter a valid email and permission type"}), 400

    expiry_value = None

    if expires_at:
        try:
            expiry_value = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
            if expiry_value.tzinfo is not None:
                expiry_value = expiry_value.astimezone().replace(tzinfo=None)
            if expiry_value <= datetime.now():
                return jsonify({"status": "error", "message": "Expiry must be in the future"}), 400
        except (ValueError, AttributeError):
            return jsonify({"status": "error", "message": "Invalid expiry date"}), 400

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            """
            SELECT file_id, owner_id, department_id, classification_level
            FROM files
            WHERE file_id = %s
            """,
            (file_id,)
        )
        file_record = cursor.fetchone()

        if file_record is None:
            return jsonify({"status": "error", "message": "File not found"}), 404

        if user_id != file_record["owner_id"] and not is_admin(cursor, user_id):
            return jsonify({"status": "error", "message": "Only the file owner or an administrator can grant permissions"}), 403

        cursor.execute(
            """
            SELECT user_id, department_id, clearance_level, status
            FROM users
            WHERE email = %s
            """,
            (email,)
        )
        recipient = cursor.fetchone()

        if recipient is None or recipient["status"].lower() != "active":
            return jsonify({"status": "error", "message": "Recipient not found or inactive"}), 404

        if recipient["user_id"] == file_record["owner_id"]:
            return jsonify({"status": "error", "message": "The file owner already has owner access"}), 400

        if recipient["clearance_level"] < file_record["classification_level"]:
            return jsonify({"status": "error", "message": "MAC denied: recipient clearance is insufficient"}), 403

        cursor.execute(
            """
            SELECT policy_id
            FROM department_policies
            WHERE file_department_id = %s
              AND blocked_department_id = %s
            LIMIT 1
            """,
            (file_record["department_id"], recipient["department_id"])
        )

        if cursor.fetchone():
            return jsonify({"status": "error", "message": "MAC denied: department policy blocks this recipient"}), 403

        cursor.execute(
            """
            SELECT permission_id
            FROM file_permissions
            WHERE file_id = %s
              AND grantee_user_id = %s
              AND permission_type = %s
            """,
            (file_id, recipient["user_id"], permission_type)
        )

        if cursor.fetchone():
            return jsonify({"status": "error", "message": "This permission already exists"}), 409

        cursor.execute(
            """
            INSERT INTO file_permissions
                (file_id, grantee_user_id, permission_type, granted_by, expires_at)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (file_id, recipient["user_id"], permission_type, user_id, expiry_value)
        )

        permission_id = cursor.lastrowid

        cursor.execute(
            """
            INSERT INTO audit_logs (actor_id, file_id, action, result, details)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                user_id, file_id, "DAC_PERMISSION_GRANTED", "SUCCESS",
                f"{permission_type} granted to {email}; permission ID {permission_id}"
            )
        )

        conn.commit()

        return jsonify({
            "status": "success",
            "message": "Permission granted",
            "permission_id": permission_id
        }), 201

    except Error:
        if conn is not None:
            conn.rollback()
        app.logger.exception("Failed to grant file permission")
        return jsonify({"status": "error", "message": "Could not grant permission"}), 500

    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


@app.route("/api/files/<int:file_id>/permissions/<int:permission_id>", methods=["DELETE"])
def revoke_file_permission(file_id, permission_id):
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify({"status": "error", "message": "Authentication required"}), 401

    conn = None
    cursor = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT owner_id FROM files WHERE file_id = %s",
            (file_id,)
        )
        file_record = cursor.fetchone()

        if file_record is None:
            return jsonify({"status": "error", "message": "File not found"}), 404

        if user_id != file_record["owner_id"] and not is_admin(cursor, user_id):
            return jsonify({"status": "error", "message": "Only the file owner or an administrator can revoke permissions"}), 403

        cursor.execute(
            """
            SELECT permission_type, grantee_user_id
            FROM file_permissions
            WHERE permission_id = %s AND file_id = %s
            """,
            (permission_id, file_id)
        )
        permission = cursor.fetchone()

        if permission is None:
            return jsonify({"status": "error", "message": "Permission not found"}), 404

        cursor.execute(
            """
            DELETE FROM file_permissions
            WHERE permission_id = %s AND file_id = %s
            """,
            (permission_id, file_id)
        )

        cursor.execute(
            """
            INSERT INTO audit_logs (actor_id, file_id, action, result, details)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                user_id, file_id, "DAC_PERMISSION_REVOKED", "SUCCESS",
                f"Revoked {permission['permission_type']} from user ID {permission['grantee_user_id']}; permission ID {permission_id}"
            )
        )

        conn.commit()

        return jsonify({
            "status": "success",
            "message": "Permission revoked"
        }), 200

    except Error:
        if conn is not None:
            conn.rollback()
        app.logger.exception("Failed to revoke file permission")
        return jsonify({"status": "error", "message": "Could not revoke permission"}), 500

    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


@app.route("/api/files/<int:file_id>/download", methods=["GET"])
def download_file(file_id):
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

        cursor.execute("""
            SELECT f.file_id, f.filename, f.owner_id,
                   f.department_id, f.classification_level,
                   f.storage_path, u.department_id AS user_department,
                   u.clearance_level, u.status
            FROM files f
            JOIN users u ON u.user_id = %s
            WHERE f.file_id = %s
        """, (user_id, file_id))

        record = cursor.fetchone()

        if record is None or str(record["status"]).lower() != "active":
            return jsonify({
                "status": "error",
                "message": "File or active user not found"
            }), 404

        # MAC: clearance must meet file classification.
        if record["clearance_level"] < record["classification_level"]:
            return jsonify({
                "status": "error",
                "message": "MAC denied: insufficient clearance"
            }), 403

        # MAC: enforce department restrictions.
        cursor.execute("""
            SELECT 1
            FROM department_policies
            WHERE file_department_id = %s
              AND blocked_department_id = %s
            LIMIT 1
        """, (record["department_id"], record["user_department"]))

        if cursor.fetchone():
            return jsonify({
                "status": "error",
                "message": "MAC denied: department policy blocks access"
            }), 403

        # DAC: owner or explicit DOWNLOAD permission.
        allowed = user_id == record["owner_id"]

        if not allowed:
            cursor.execute("""
                SELECT 1
                FROM file_permissions
                WHERE file_id = %s
                  AND grantee_user_id = %s
                  AND permission_type = 'DOWNLOAD'
                  AND (expires_at IS NULL OR expires_at > NOW())
                LIMIT 1
            """, (file_id, user_id))

            allowed = cursor.fetchone() is not None

        if not allowed:
            cursor.execute("""
                INSERT INTO audit_logs
                    (actor_id, file_id, action, result, details)
                VALUES (%s, %s, 'FILE_DOWNLOAD', 'DENIED',
                        'No valid DOWNLOAD permission')
            """, (user_id, file_id))
            conn.commit()

            return jsonify({
                "status": "error",
                "message": "DAC denied: download permission required"
            }), 403

        # Only serve files located inside the storage directory.
        storage_root = Path(app.root_path, "storage").resolve()
        file_path = (Path(app.root_path) /
                     record["storage_path"]).resolve()

        if not file_path.is_relative_to(storage_root):
            return jsonify({
                "status": "error",
                "message": "Invalid storage path"
            }), 400

        if not file_path.is_file():
            return jsonify({
                "status": "error",
                "message": "Stored file not found"
            }), 404

        cursor.execute("""
            INSERT INTO audit_logs
                (actor_id, file_id, action, result, details)
            VALUES (%s, %s, 'FILE_DOWNLOAD', 'SUCCESS',
                    'Authorized file download')
        """, (user_id, file_id))
        conn.commit()

        return send_file(
            file_path,
            as_attachment=True,
            download_name=record["filename"]
        )

    except Error:
        if conn is not None:
            conn.rollback()

        app.logger.exception("File download failed")
        return jsonify({
            "status": "error",
            "message": "Could not process download"
        }), 500

    finally:
        if cursor is not None:
            cursor.close()

        if conn is not None and conn.is_connected():
            conn.close()

@app.route("/api/audit-logs", methods=["GET"])
def get_audit_logs():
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

        cursor.execute("""
            SELECT
                a.log_id,
                u.email AS actor,
                a.file_id,
                a.action,
                a.result,
                a.details,
                a.created_at
            FROM audit_logs a
            LEFT JOIN users u ON u.user_id = a.actor_id
            ORDER BY a.created_at DESC, a.log_id DESC
            LIMIT 100
        """)

        logs = cursor.fetchall()

        return jsonify({
            "status": "success",
            "logs": logs
        }), 200

    except Error:
        app.logger.exception("Failed to retrieve audit logs")
        return jsonify({
            "status": "error",
            "message": "Could not retrieve audit logs"
        }), 500

    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


@app.route("/api/files", methods=["GET"])
def list_files():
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

        cursor.execute("""
            SELECT
                f.file_id,
                f.filename,
                f.department_id,
                d.department_name AS department,
                f.classification_level,
                f.owner_id,
                u.full_name AS owner
            FROM files f
            JOIN departments d
                ON d.department_id = f.department_id
            JOIN users u
                ON u.user_id = f.owner_id
            ORDER BY f.file_id DESC
        """)

        files = cursor.fetchall()

        # Convert numeric classification levels to readable labels.
        for file in files:
            level = file["classification_level"]

            file["classification"] = {
                1: "LOW",
                2: "MEDIUM",
                3: "HIGH"
            }.get(level, str(level))

            file["clearance"] = f"L{level}"

        return jsonify({
            "status": "success",
            "files": files
        }), 200

    except Error:
        app.logger.exception("Failed to retrieve files")
        return jsonify({
            "status": "error",
            "message": "Could not retrieve files"
        }), 500

    finally:
        if cursor is not None:
            cursor.close()

        if conn is not None and conn.is_connected():
            conn.close()



# ---------- FILE UPLOAD ----------

BASE_DIR = Path(__file__).resolve().parent
STORAGE_DIR = BASE_DIR / "storage"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024  # 20 MB

ALLOWED_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".txt",
    ".csv", ".xlsx", ".png", ".jpg", ".jpeg"
}

@app.route("/api/files/upload", methods=["POST"])
def upload_file():
    user_id = session.get("user_id")

    if user_id is None:
        return jsonify({
            "status": "error",
            "message": "Please log in first"
        }), 401

    uploaded = request.files.get("file")
    department_name = request.form.get("department", "").strip()
    classification = request.form.get("classification", "").strip().upper()

    if not uploaded or not uploaded.filename:
        return jsonify({
            "status": "error",
            "message": "Select a file to upload"
        }), 400

    filename = secure_filename(uploaded.filename)
    extension = Path(filename).suffix.lower()

    if not filename or extension not in ALLOWED_EXTENSIONS:
        return jsonify({
            "status": "error",
            "message": "File type not allowed"
        }), 400

    levels = {"LOW": 1, "MEDIUM": 2, "HIGH": 3}

    if classification not in levels:
        return jsonify({
            "status": "error",
            "message": "Invalid classification level"
        }), 400

    conn = None
    cursor = None
    saved_path = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        # Confirm the logged-in user is active and get their clearance.
        cursor.execute("""
            SELECT department_id, clearance_level, status
            FROM users
            WHERE user_id = %s
        """, (user_id,))
        user = cursor.fetchone()

        if not user or str(user["status"]).lower() != "active":
            return jsonify({
                "status": "error",
                "message": "Active user not found"
            }), 403

        if user["clearance_level"] < levels[classification]:
            return jsonify({
                "status": "error",
                "message": "Your clearance is too low for this classification"
            }), 403

        # Resolve the target department by its name.
        cursor.execute("""
            SELECT department_id
            FROM departments
            WHERE department_name = %s
        """, (department_name,))
        department = cursor.fetchone()

        if not department:
            return jsonify({
                "status": "error",
                "message": "Invalid department"
            }), 400

        department_id = department["department_id"]

        # Enforce the existing department policy.
        cursor.execute("""
            SELECT 1
            FROM department_policies
            WHERE file_department_id = %s
              AND blocked_department_id = %s
            LIMIT 1
        """, (department_id, user["department_id"]))

        if cursor.fetchone():
            return jsonify({
                "status": "error",
                "message": "Department policy blocks uploads to this department"
            }), 403

        # Read the file and calculate its checksum.
        content = uploaded.read()

        if not content:
            return jsonify({
                "status": "error",
                "message": "The selected file is empty"
            }), 400

        checksum = hashlib.sha256(content).hexdigest()

        # Use a unique disk filename to prevent overwriting another upload.
        import uuid
        disk_name = f"{uuid.uuid4().hex}_{filename}"
        saved_path = STORAGE_DIR / disk_name
        relative_path = f"storage/{disk_name}"

        with open(saved_path, "wb") as output:
            output.write(content)

        cursor.execute("""
            INSERT INTO files (
                filename,
                owner_id,
                department_id,
                classification_level,
                storage_path,
                checksum
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            filename,
            user_id,
            department_id,
            levels[classification],
            relative_path,
            checksum
        ))

        file_id = cursor.lastrowid

        cursor.execute("""
            INSERT INTO audit_logs (
                actor_id, file_id, action, result, details
            )
            VALUES (%s, %s, %s, %s, %s)
        """, (
            user_id,
            file_id,
            "FILE_UPLOAD",
            "SUCCESS",
            f"Uploaded {filename} to department {department_name}"
        ))

        conn.commit()

        return jsonify({
            "status": "success",
            "message": "File uploaded successfully",
            "file_id": file_id
        }), 201

    except Error:
        if conn is not None:
            conn.rollback()

        # Remove the saved file if the database transaction fails.
        if saved_path is not None and saved_path.exists():
            saved_path.unlink()

        app.logger.exception("File upload failed")
        return jsonify({
            "status": "error",
            "message": "Could not save file to the database"
        }), 500

    except OSError:
        if conn is not None:
            conn.rollback()

        if saved_path is not None and saved_path.exists():
            saved_path.unlink()

        app.logger.exception("Could not save uploaded file")
        return jsonify({
            "status": "error",
            "message": "Could not save the uploaded file"
        }), 500

    finally:
        if cursor is not None:
            cursor.close()

        if conn is not None and conn.is_connected():
            conn.close()


@app.route("/api/files/<int:file_id>/delete", methods=["DELETE"])
def delete_file(file_id):
    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "status": "error",
            "message": "Please log in first"
        }), 401

    conn = None
    cursor = None
    file_path = None

    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        # Check file and owner
        cursor.execute("""
            SELECT file_id, filename, owner_id, storage_path
            FROM files
            WHERE file_id = %s
        """, (file_id,))
        file_record = cursor.fetchone()

        if not file_record:
            return jsonify({
                "status": "error",
                "message": "File not found"
            }), 404

        # Only owner or admin can delete
        if file_record["owner_id"] != user_id and not is_admin(cursor, user_id):
            return jsonify({
                "status": "error",
                "message": "Only the file owner or an admin can delete this file"
            }), 403

        # Resolve the path safely within storage/
        storage_dir = (Path(app.root_path) / "storage").resolve()
        candidate = (Path(app.root_path) / file_record["storage_path"]).resolve()

        if not candidate.is_relative_to(storage_dir):
            return jsonify({
                "status": "error",
                "message": "Invalid file storage path"
            }), 400

        file_path = candidate

        # Delete dependent rows first. Audit logs are preserved.
        cursor.execute(
            "DELETE FROM file_permissions WHERE file_id = %s",
            (file_id,)
        )
        cursor.execute(
            "DELETE FROM file_versions WHERE file_id = %s",
            (file_id,)
        )

        # Keep a record of the deletion in the audit log.
        cursor.execute("""
            INSERT INTO audit_logs
                (actor_id, file_id, action, result, details)
            VALUES (%s, %s, %s, %s, %s)
        """, (
            user_id,
            file_id,
            "FILE_DELETE",
            "SUCCESS",
            f"Deleted file: {file_record['filename']}"
        ))

        cursor.execute(
            "DELETE FROM files WHERE file_id = %s",
            (file_id,)
        )

        conn.commit()

        # Delete the physical file only after the database succeeds.
        if file_path.is_file():
            file_path.unlink()

        return jsonify({
            "status": "success",
            "message": "File deleted successfully"
        }), 200

    except Error:
        if conn:
            conn.rollback()

        app.logger.exception("File deletion failed")
        return jsonify({
            "status": "error",
            "message": "Database error while deleting file"
        }), 500

    except OSError:
        app.logger.exception("Physical file deletion failed")
        return jsonify({
            "status": "error",
            "message": "Database record was deleted, but the physical file could not be removed"
        }), 500

    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


@app.route("/api/dashboard/stats", methods=["GET"])
def dashboard_stats():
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

        cursor.execute("""
            SELECT
                (SELECT COUNT(*) FROM files) AS total_files,
                (SELECT COUNT(*) FROM users
                 WHERE LOWER(status) = 'active') AS active_users,
                (SELECT COUNT(*) FROM file_permissions) AS permissions_granted
        """)

        stats = cursor.fetchone()

        return jsonify({
            "status": "success",
            "stats": stats
        }), 200

    except Error:
        app.logger.exception("Failed to load dashboard statistics")
        return jsonify({
            "status": "error",
            "message": "Could not load dashboard statistics"
        }), 500

    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


if __name__ == "__main__":
    app.run(debug=True)

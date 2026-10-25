
from flask import Flask, jsonify, request
from mysql.connector import Error
from db import get_connection
from werkzeug.security import check_password_hash

app = Flask(__name__)

@app.route("/")
def home(): 
    return jsonify({
        "project": "SecureShare",
        "message": "Backend is Running",
        "status": "success"
    })

@app.route("/api/health")
def health(): 
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("Select database(), version()")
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
            "msg": "Database connection failed"
        }), 500

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()



@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({
            "status": "error",
            "message": "Email and password are required"
        }), 400

    conn = None
    c = None

    try:
        conn = get_connection()
        c = conn.cursor(dictionary=True)

        c.execute(
            """
            SELECT user_id, full_name, email, password_hash,
                   department_id, status, clearance_level
            FROM users
            WHERE email = %s
            LIMIT 1
            """,
            (email,)
        )

        user = c.fetchone()

        # Check whether the user exists and is active.
        if user is None or user["status"].lower() != "active":
            return jsonify({
                "status": "error",
                "message": "Invalid email or password"
            }), 401

        # Verify the entered password against its stored hash.
        if not check_password_hash(user["password_hash"], password):
            return jsonify({
                "status": "error",
                "message": "Invalid email or password"
            }), 401

        # Login successful.
        return jsonify({
            "status": "success",
            "message": "Login credentials verified",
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
            "message": "Unable to process login right now"
        }), 500

    finally:
        if c is not None:
            c.close()

        if conn is not None and conn.is_connected():
            conn.close()


if __name__ == "__main__":
    app.run(debug = True)


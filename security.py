
from mysql.connector import Error


VALID_PERMISSIONS = {"VIEW", "DOWNLOAD", "EDIT", "SHARE"}


def check_file_access(connection, user_id, file_id, required_permission="VIEW"):
    """
    Return (allowed, reason).

    MAC checks run before DAC checks.
    The caller must supply an authenticated user's ID.
    """

    required_permission = required_permission.upper()

    if required_permission not in VALID_PERMISSIONS:
        return False, "Invalid permission type"

    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        # 1. Load the active user.
        cursor.execute(
            """
            SELECT user_id, department_id, clearance_level, status
            FROM users
            WHERE user_id = %s
            """,
            (user_id,)
        )
        user = cursor.fetchone()

        if user is None or user["status"].upper() != "ACTIVE":
            return False, "User is missing or inactive"

        # 2. Load the file metadata.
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
            return False, "File not found"

        # 3. MAC: the user's clearance must meet classification.
        if user["clearance_level"] < file_record["classification_level"]:
            return False, "MAC denied: insufficient clearance"

        # 4. MAC: check mandatory department restrictions.
        cursor.execute(
            """
            SELECT policy_id
            FROM department_policies
            WHERE file_department_id = %s
              AND blocked_department_id = %s
            LIMIT 1
            """,
            (
                file_record["department_id"],
                user["department_id"]
            )
        )

        if cursor.fetchone() is not None:
            return False, "MAC denied: department policy blocks access"

        # 5. DAC: the owner can access their own file.
        if user_id == file_record["owner_id"]:
            return True, "Allowed: file owner"

        # 6. DAC: otherwise, check the specific permission.
        cursor.execute(
            """
            SELECT permission_id
            FROM file_permissions
            WHERE file_id = %s
              AND grantee_user_id = %s
              AND permission_type = %s
              AND (expires_at IS NULL OR expires_at > NOW())
            LIMIT 1
            """,
            (file_id, user_id, required_permission)
        )

        if cursor.fetchone() is not None:
            return True, "Allowed: DAC permission granted"

        return False, "DAC denied: no valid permission"

    except Error:
        # Fail closed: a database error must never grant access.
        raise

    finally:
        if cursor is not None:
            cursor.close()

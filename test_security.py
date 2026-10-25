
from db import get_connection
from security import check_file_access


def test_access(user_id, file_id, permission="VIEW"):
    connection = get_connection()

    try:
        allowed, reason = check_file_access(
            connection,
            user_id,
            file_id,
            permission
        )

        print(
            f"user={user_id}, file={file_id}, "
            f"permission={permission}: "
            f"{'ALLOW' if allowed else 'DENY'} — {reason}"
        )
    finally:
        connection.close()


if __name__ == "__main__":
    # Use IDs from your current database.
    test_access(user_id=2, file_id=2, permission="VIEW")
    test_access(user_id=3, file_id=2, permission="VIEW")
    test_access(user_id=2, file_id=1, permission="VIEW")

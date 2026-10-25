import sys
from pathlib import Path
from getpass import getpass

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from werkzeug.security import generate_password_hash
from db import get_connection


def main():
    email = input("Enter user's email: ").strip().lower()
    password = getpass("Enter a new password: ") #module used to accept sensitive command line inputs like password
    confirm = getpass("Confirm password: ")

    if len(password) < 12:
        print("Use a password with at least 12 characters.")
        return

    if password != confirm:
        print("Passwords do not match.")
        return

    connection = None
    cursor = None


    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("select user_id from users where email = %s", (email,))

        user = cursor.fetchone()

        if user is None: 
            print("No user found with that email.")
            return

        pass_hash = generate_password_hash(password)

        cursor.execute("Update users set password_hash = %s where user_id = %s", (pass_hash, user[0]))

        connection.commit()

        print(f"Password hash update for {email}")

    except Exception:
        if connection is not None:
            connection.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()
        if connection is not None and connection.is_connected():
            connection.close()

if __name__ == "__main__":
    main()

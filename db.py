
import os

import mysql.connector
from dotenv import load_dotenv
from mysql.connector import Error

# Load credentials from .env
load_dotenv()


def get_connection():
    """Create and return a MySQL database connection."""
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "corporate_file_portal"),
    )


if __name__ == "__main__":
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("SELECT DATABASE(), VERSION()")
        database_name, mysql_version = cursor.fetchone()

        print("MySQL connection successful!")
        print(f"Database: {database_name}")
        print(f"MySQL version: {mysql_version}")

        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()

        print("\nTables found:")
        for (table_name,) in tables:
            print(f"- {table_name}")

        print(f"\nTotal tables: {len(tables)}")

    except Error as error:
        print("MySQL connection failed.")
        print(f"Error: {error}")

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None and connection.is_connected():
            connection.close()
            print("\nDatabase connection closed.")

import os
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv

PROJECT_DIR = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_DIR / ".env")

connection = None

try:
    connection = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
    )

    cursor = connection.cursor()
    cursor.execute("SELECT DATABASE(), VERSION()")

    database, version = cursor.fetchone()

    print(f"Connected database: {database}")
    print(f"MySQL version: {version}")

except mysql.connector.Error as error:
    print(f"MySQL connection failed: {error}")

finally:
    if connection is not None and connection.is_connected():
        cursor.close()
        connection.close()
        print("Connection closed.")
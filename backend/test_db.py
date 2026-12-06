# Simple diagnostic script to test whether the configured MySQL connection works.
from db import get_connection

conn = get_connection()

if conn.is_connected():
    print("MySQL connected successfully!")

conn.close()
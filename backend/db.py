"""MySQL persistence helpers for AgriYield.

Set AGRIYIELD_DB_HOST, AGRIYIELD_DB_USER, AGRIYIELD_DB_PASSWORD,
and AGRIYIELD_DB_NAME in your environment before running the API.
"""
import os
from contextlib import contextmanager

import mysql.connector


def get_connection():
    return mysql.connector.connect(
        host=os.getenv("AGRIYIELD_DB_HOST", "localhost"),
        user=os.getenv("AGRIYIELD_DB_USER", "root"),
        password=os.getenv("AGRIYIELD_DB_PASSWORD", "Ajay@123"),
        database=os.getenv("AGRIYIELD_DB_NAME", "agriyield"),
    )


@contextmanager
def database_cursor(dictionary=False):
    conn = get_connection()
    cursor = conn.cursor(dictionary=dictionary)
    try:
        yield conn, cursor
    finally:
        cursor.close()
        conn.close()


def save_assessment(data):
    query = """
        INSERT INTO assessments (
            state, district, soil, crop, yield_per_hectare, area,
            price_per_kg, total_production, gross_revenue, financing_estimate
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    values = (
        data["state"], data["district"], data["soil"], data["crop"],
        data["yield_per_hectare"], data["area"], data["price_per_kg"],
        data["total_production"], data["gross_revenue"],
        data["financing_estimate"],
    )
    with database_cursor() as (conn, cursor):
        cursor.execute(query, values)
        conn.commit()
        return cursor.lastrowid


def get_assessments():
    with database_cursor(dictionary=True) as (_, cursor):
        cursor.execute("SELECT * FROM assessments ORDER BY created_at DESC")
        return cursor.fetchall()


def delete_assessment(assessment_id):
    with database_cursor() as (conn, cursor):
        cursor.execute("DELETE FROM assessments WHERE id = %s", (assessment_id,))
        conn.commit()
        return cursor.rowcount


def get_assessment_by_id(assessment_id):
    with database_cursor(dictionary=True) as (_, cursor):
        cursor.execute("SELECT * FROM assessments WHERE id = %s", (assessment_id,))
        return cursor.fetchone()


def get_dashboard_data():
    with database_cursor(dictionary=True) as (_, cursor):
        cursor.execute("""
            SELECT id, state, district, crop, yield_per_hectare, created_at
            FROM assessments
            ORDER BY created_at DESC
        """)
        return cursor.fetchall()

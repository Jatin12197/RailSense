
import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).resolve().parent / "railsense.db"


def get_connection():
    return sqlite3.connect(DB_PATH)


def create_table():

    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                section_id INTEGER,
                temperature REAL,
                vibration REAL,
                strain REAL,
                prediction TEXT,
                confidence REAL,
                maintenance_alert INTEGER
            )
        """)

    print("RailSense database initialized.")


def save_prediction(
    timestamp,
    section_id,
    temperature,
    vibration,
    strain,
    prediction,
    confidence,
    maintenance_alert
):

    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO predictions (
                timestamp, section_id, temperature,
                vibration, strain, prediction,
                confidence, maintenance_alert
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            timestamp,
            section_id,
            temperature,
            vibration,
            strain,
            prediction,
            confidence,
            int(maintenance_alert)
        ))

        return cursor.lastrowid


def get_all_predictions():

    with get_connection() as conn:
        cursor = conn.execute("""
            SELECT * FROM predictions ORDER BY id
        """)
        return cursor.fetchall()


def get_prediction_count():

    with get_connection() as conn:
        cursor = conn.execute("""
            SELECT COUNT(*) FROM predictions
        """)
        return cursor.fetchone()[0]

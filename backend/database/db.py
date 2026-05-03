import json
import logging
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "careguard.db"
RETRAIN_THRESHOLD = 500

logger = logging.getLogger(__name__)


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    with _get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS patients (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                name             TEXT    NOT NULL,
                age              INTEGER NOT NULL,
                input_features   TEXT    NOT NULL,
                risk_probability REAL    NOT NULL,
                risk_level       TEXT    NOT NULL,
                shap_factors     TEXT,
                care_plan        TEXT,
                outcome          TEXT,
                created_at       TEXT    NOT NULL
            )
        """)
        try:
            conn.execute("ALTER TABLE patients ADD COLUMN prompt_version TEXT DEFAULT 'v1'")
        except Exception:
            pass  # column already exists
        conn.commit()


def save_patient(
    name: str,
    age: int,
    input_features: dict,
    risk_probability: float,
    risk_level: str,
    shap_factors: list,
    care_plan: str,
    prompt_version: str = 'v2',
) -> int:
    now = datetime.now(timezone.utc).isoformat()
    with _get_conn() as conn:
        cursor = conn.execute(
            """INSERT INTO patients
               (name, age, input_features, risk_probability, risk_level,
                shap_factors, care_plan, outcome, created_at, prompt_version)
               VALUES (?, ?, ?, ?, ?, ?, ?, NULL, ?, ?)""",
            (
                name,
                age,
                json.dumps(input_features),
                risk_probability,
                risk_level,
                json.dumps(shap_factors),
                care_plan,
                now,
                prompt_version,
            ),
        )
        conn.commit()
        return cursor.lastrowid


def get_all_patients() -> list[dict]:
    with _get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM patients ORDER BY risk_probability DESC, created_at DESC"
        ).fetchall()
    result = []
    for row in rows:
        r = dict(row)
        r['input_features'] = json.loads(r['input_features'])
        r['shap_factors'] = json.loads(r['shap_factors']) if r['shap_factors'] else []
        result.append(r)
    return result


def get_patient(patient_id: int) -> dict | None:
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT * FROM patients WHERE id = ?", (patient_id,)
        ).fetchone()
    if row is None:
        return None
    r = dict(row)
    r['input_features'] = json.loads(r['input_features'])
    r['shap_factors'] = json.loads(r['shap_factors']) if r['shap_factors'] else []
    return r


def update_outcome(patient_id: int, outcome: str) -> bool:
    with _get_conn() as conn:
        cursor = conn.execute(
            "UPDATE patients SET outcome = ? WHERE id = ?",
            (outcome, patient_id),
        )
        conn.commit()
        updated = cursor.rowcount > 0

    if updated:
        check_retrain_trigger()
    return updated


def check_retrain_trigger():
    with _get_conn() as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM patients WHERE outcome IS NOT NULL"
        ).fetchone()[0]

    if count >= RETRAIN_THRESHOLD:
        logger.warning(
            "Retrain threshold reached (%d outcomes recorded) — "
            "run model/train.py to update model.",
            count,
        )
        print(
            f"[CareGuard] Retrain threshold reached ({count} outcomes) — "
            "run model/train.py to update model."
        )

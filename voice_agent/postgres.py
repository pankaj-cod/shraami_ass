"""All PostgreSQL access. Each function is one transaction."""
from typing import Optional

import psycopg
from psycopg.rows import dict_row

from . import config


def connect() -> psycopg.Connection:
    return psycopg.connect(config.PG_DSN, row_factory=dict_row, connect_timeout=5)


def reset() -> None:
    with connect() as db:
        for name in ("schema.sql", "seed.sql"):
            db.execute((config.ROOT / "db" / name).read_text(encoding="utf-8"))


def tomorrows_visits() -> list[dict]:
    """Visits still to be confirmed. The phone number is left out so it never reaches a prompt or a trace."""
    with connect() as db:
        return db.execute("""
            SELECT v.id, v.customer_id, c.name, c.language, v.appliance, s.slot_id AS slot
            FROM visits v JOIN customers c ON c.id = v.customer_id JOIN schedule s ON s.visit_id = v.id
            WHERE v.visit_date = CURRENT_DATE + 1 AND v.status = 'booked' AND NOT c.do_not_call
            ORDER BY v.id""").fetchall()


def slot_labels() -> dict[str, str]:
    with connect() as db:
        return {r["id"]: r["label"] for r in db.execute("SELECT id, label FROM slots ORDER BY id")}


def save_call_response(visit_id: int, attempt: int, raw_input: Optional[str], outcome: str) -> None:
    with connect() as db:
        db.execute("INSERT INTO call_responses (visit_id, attempt, raw_input, outcome) VALUES (%s,%s,%s,%s)",
                   (visit_id, attempt, raw_input, outcome))


def mark_do_not_call(customer_id: int) -> None:
    with connect() as db:
        db.execute("UPDATE customers SET do_not_call = TRUE WHERE id = %s", (customer_id,))


def open_places() -> list[tuple[str, int]]:
    """(slot, technician) pairs that are free tomorrow."""
    with connect() as db:
        rows = db.execute("""
            SELECT sl.id AS slot, t.id AS tech FROM slots sl CROSS JOIN technicians t
            WHERE NOT EXISTS (SELECT 1 FROM schedule s WHERE s.visit_date = CURRENT_DATE + 1
                              AND s.slot_id = sl.id AND s.technician_id = t.id)
            ORDER BY sl.id, t.id""").fetchall()
    return [(r["slot"], r["tech"]) for r in rows]


def set_visit(visit_id: int, status: str, reason: str, problem: Optional[str] = None, landmark: Optional[str] = None) -> None:
    """Keep the visit in its slot as 'confirmed' or 'on_hold'."""
    with connect() as db:
        db.execute("UPDATE visits SET status=%s, problem=%s, landmark=%s WHERE id=%s", (status, problem, landmark, visit_id))
        db.execute("UPDATE schedule SET status=%s, reason=%s WHERE visit_id=%s", (status, reason, visit_id))


def release_visit(visit_id: int, status: str) -> None:
    """Free the technician slot of a visit that is 'cancelled' or 'needs_new_date'."""
    with connect() as db:
        db.execute("UPDATE visits SET status=%s WHERE id=%s", (status, visit_id))
        db.execute("DELETE FROM schedule WHERE visit_id=%s", (visit_id,))


def move_visit(visit_id: int, new_slot: str, reason: str, problem: Optional[str], landmark: Optional[str]) -> Optional[str]:
    """Move to a free technician in new_slot. Returns the technician, or None if the slot is full.

    One UPDATE gives up the old place and takes the new one, so the customer always holds
    exactly one slot. If someone else takes the place first, the UNIQUE constraint rejects us.
    """
    for slot, tech in open_places():
        if slot != new_slot:
            continue
        try:
            with connect() as db:
                db.execute("UPDATE schedule SET slot_id=%s, technician_id=%s, status='confirmed', reason=%s WHERE visit_id=%s",
                           (new_slot, tech, reason, visit_id))
                db.execute("UPDATE visits SET status='confirmed', problem=%s, landmark=%s WHERE id=%s", (problem, landmark, visit_id))
                return db.execute("SELECT name FROM technicians WHERE id=%s", (tech,)).fetchone()["name"]
        except psycopg.errors.UniqueViolation:
            continue
    return None


def waiting_customers() -> list[dict]:
    with connect() as db:
        return db.execute("""
            SELECT w.*, c.name FROM waiting_list w JOIN customers c ON c.id = w.customer_id
            WHERE w.status = 'waiting' AND NOT c.do_not_call ORDER BY w.joined_at""").fetchall()


def schedule_waiting(waiting_id: int, slot: str, tech: int, reason: str) -> bool:
    try:
        with connect() as db:
            db.execute("""INSERT INTO schedule (visit_date, slot_id, technician_id, waiting_id, status, reason)
                          VALUES (CURRENT_DATE + 1, %s, %s, %s, 'from_waiting_list', %s)""", (slot, tech, waiting_id, reason))
            db.execute("UPDATE waiting_list SET status='scheduled' WHERE id=%s", (waiting_id,))
        return True
    except psycopg.errors.UniqueViolation:
        return False


def schedule_by_technician() -> list[dict]:
    with connect() as db:
        return db.execute((config.ROOT / "db" / "queries.sql").read_text(encoding="utf-8")).fetchall()

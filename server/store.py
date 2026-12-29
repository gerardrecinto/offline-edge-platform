import os
import pathlib

import psycopg
from psycopg.rows import dict_row

SCHEMA = pathlib.Path(__file__).with_name("schema.sql").read_text()
LIMITS = {"temp_high": ("temp_c", lambda v: v > 85), "volts_low": ("volts", lambda v: v < 11.0)}


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row, autocommit=True)


def init():
    # ingest and api both start here; without the lock CREATE TABLE can race
    with connect() as db, db.transaction():
        db.execute("SELECT pg_advisory_xact_lock(1)")
        db.execute(SCHEMA)


def save(db, device_id, readings):
    """Store a batch once. Returns the rows that were new, so a resend does nothing."""
    new = []
    with db.transaction():
        for r in readings:
            row = db.execute(
                "INSERT INTO readings VALUES (%s,%s,to_timestamp(%s),%s,%s) ON CONFLICT DO NOTHING RETURNING seq",
                (device_id, r["seq"], r["unix_ms"] / 1000, r["temp_c"], r["volts"])).fetchone()
            if row:
                new.append(r)
    return new


def breaches(reading):
    return [(rule, reading[field]) for rule, (field, bad) in LIMITS.items() if bad(reading[field])]


def raise_alerts(db, device_id, reading):
    for rule, value in breaches(reading):
        db.execute("INSERT INTO alerts(device_id,seq,rule,value) VALUES (%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                   (device_id, reading["seq"], rule, value))

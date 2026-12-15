"""Local snapshot history. Compare and append in one write transaction."""
import sqlite3
import json
from contextlib import closing
from datetime import datetime, timezone
from .drift import compare


class Store:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS snapshots (id INTEGER PRIMARY KEY, dataset TEXT NOT NULL, observed_at TEXT NOT NULL, profile TEXT NOT NULL, findings TEXT NOT NULL)')
            db.execute('CREATE INDEX IF NOT EXISTS dataset_history ON snapshots(dataset, id)')

    def record(self, dataset, profile):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            previous = db.execute('SELECT id, profile FROM snapshots WHERE dataset=? ORDER BY id DESC LIMIT 1', (dataset,)).fetchone()
            findings = compare(json.loads(previous[1]), profile) if previous else []
            now = datetime.now(timezone.utc).isoformat()
            cur = db.execute('INSERT INTO snapshots(dataset, observed_at, profile, findings) VALUES (?, ?, ?, ?)', (dataset, now, json.dumps(profile, allow_nan=False), json.dumps(findings, allow_nan=False)))
            return {'snapshot_id': cur.lastrowid, 'baseline_id': previous[0] if previous else None, 'findings': findings}

    def history(self, dataset):
        with closing(sqlite3.connect(self.path)) as db:
            return [dict(id=i, observed_at=t, profile=json.loads(p), findings=json.loads(f)) for i,t,p,f in db.execute('SELECT id, observed_at, profile, findings FROM snapshots WHERE dataset=? ORDER BY id', (dataset,))]

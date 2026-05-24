import sqlite3
import json
import os
from datetime import datetime
from .models import ReviewResult


class ReviewStore:
    def __init__(self, db_path: str = "./data/reviews.db"):
        os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self._init()

    def _init(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS reviews (
                id TEXT PRIMARY KEY,
                pr_url TEXT,
                files_reviewed INTEGER,
                issues TEXT,
                summary TEXT,
                total_tokens INTEGER,
                execution_time REAL,
                created_at TEXT
            );
        """)
        self.conn.commit()

    def save_review(self, result: ReviewResult):
        self.conn.execute(
            "INSERT OR REPLACE INTO reviews VALUES (?,?,?,?,?,?,?,?)",
            (result.id, result.pr_url, result.files_reviewed,
             json.dumps([i.model_dump() for i in result.issues], default=str),
             result.summary, result.total_tokens, result.execution_time,
             result.created_at.isoformat()),
        )
        self.conn.commit()

    def get_stats(self):
        row = self.conn.execute(
            "SELECT COUNT(*) as total, AVG(execution_time) as avg_time FROM reviews"
        ).fetchone()
        return {"total_reviews": row["total"] or 0, "avg_time": round(row["avg_time"] or 0, 2)}

    def close(self):
        self.conn.close()

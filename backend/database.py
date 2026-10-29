from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import json
import sqlite3


def now():
    return datetime.now(timezone.utc).isoformat()


SCHEMA = '''
CREATE TABLE IF NOT EXISTS users (
 id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE,
 password_hash TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
 token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id),
 expires_at REAL NOT NULL, last_seen REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS conversations (
 id TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id),
 title TEXT NOT NULL, title_edited INTEGER NOT NULL DEFAULT 0,
 created_at TEXT NOT NULL, updated_at TEXT NOT NULL, archived_at TEXT
);
CREATE INDEX IF NOT EXISTS conversations_owner ON conversations(user_id,updated_at);
CREATE TABLE IF NOT EXISTS messages (
 seq INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT NOT NULL UNIQUE,
 conversation_id TEXT NOT NULL REFERENCES conversations(id),
 role TEXT NOT NULL CHECK(role IN ('user','assistant')), content TEXT NOT NULL,
 status TEXT NOT NULL, created_at TEXT NOT NULL, metadata TEXT NOT NULL DEFAULT '{}',
 error_message TEXT, request_id TEXT, feedback TEXT,
 UNIQUE(conversation_id, request_id, role)
);
CREATE INDEX IF NOT EXISTS messages_conversation ON messages(conversation_id,seq);
CREATE TABLE IF NOT EXISTS audit (
 id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL,
 event TEXT NOT NULL, user_id TEXT, object_id TEXT
);
CREATE TABLE IF NOT EXISTS rate_limits (
 key TEXT PRIMARY KEY, count INTEGER NOT NULL, reset_at REAL NOT NULL
);
'''


class Database:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def connect(self, write=False):
        db = sqlite3.connect(self.path, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('PRAGMA busy_timeout=15000')
        try:
            if write:
                db.execute('BEGIN IMMEDIATE')
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.execute('PRAGMA journal_mode=WAL')
            db.execute('PRAGMA synchronous=FULL')
            db.executescript(SCHEMA)
            # Additive migrations retain every existing account and conversation.
            if 'is_guest' not in {r['name'] for r in db.execute('PRAGMA table_info(users)')}:
                db.execute('ALTER TABLE users ADD COLUMN is_guest INTEGER NOT NULL DEFAULT 0')
            columns = {r['name'] for r in db.execute('PRAGMA table_info(messages)')}
            for column in ('started_at', 'completed_at'):
                if column not in columns:
                    db.execute(f'ALTER TABLE messages ADD COLUMN {column} TEXT')
            # Preserve resumable work; legacy rows without a request ID cannot be replayed safely.
            db.execute("UPDATE messages SET started_at=NULL WHERE role='assistant' AND status='processing'")
            db.execute("UPDATE messages SET status='error',error_message=? WHERE role='assistant' AND status='processing' AND request_id IS NULL", ('Máy chủ đã khởi động lại. Câu hỏi vẫn được lưu; bạn có thể thử lại.',))

    @staticmethod
    def audit(db, event, user_id=None, object_id=None):
        # ASVS 16.2.5: no credentials or conversation text in security logs.
        db.execute('INSERT INTO audit(created_at,event,user_id,object_id) VALUES(?,?,?,?)', (now(), event, user_id, object_id))


def message_json(row, queue_position=None):
    meta = json.loads(row['metadata'])
    created = datetime.fromisoformat(row['created_at'])
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    elapsed = max(0, (datetime.now(timezone.utc) - created).total_seconds())
    duration = None
    if row['completed_at']:
        duration = max(0, (datetime.fromisoformat(row['completed_at']) - created).total_seconds())
    processing = None
    if row['status'] == 'processing':
        processing = dict(phase='generating' if row['started_at'] else 'queued',
                          queue_position=queue_position, elapsed_seconds=round(elapsed, 1),
                          started_at=row['started_at'], thinking_supported=False)
    return dict(id=row['id'], role=row['role'], content=row['content'], status=row['status'],
                created_at=row['created_at'], sources=meta.get('sources', []),
                error_message=row['error_message'], feedback=row['feedback'],
                feedback_synced=bool(row['feedback']), quality=meta.get('quality', {}),
                processing=processing, duration_seconds=round(duration, 1) if duration is not None else None)

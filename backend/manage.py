"""Local-only administration. Exports and backups contain private team data."""
import argparse
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from .config import Settings, ROOT


def backup(source, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(source) as src, sqlite3.connect(destination) as dst:
        src.backup(dst)
    return destination


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['backup', 'export'])
    args = parser.parse_args()
    source = Settings().database
    if not source.is_file():
        raise SystemExit('Database does not exist; start backend first.')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')
    if args.command == 'backup':
        print(backup(source, source.parent / 'backups' / (stamp + '.sqlite3')))
    else:
        target = source.parent / 'exports' / (stamp + '.json')
        target.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(source) as db:
            db.row_factory = sqlite3.Row
            # Never export password hashes, session tokens, or security internals.
            data = dict(users=[dict(x) for x in db.execute('SELECT id,name,email,created_at FROM users')],
                        conversations=[dict(x) for x in db.execute('SELECT * FROM conversations')],
                        messages=[dict(x) for x in db.execute('SELECT * FROM messages ORDER BY seq')])
        target.write_text(json.dumps(data, ensure_ascii=False, indent=2), 'utf-8')
        print(target)


if __name__ == '__main__':
    main()

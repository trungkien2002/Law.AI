import hashlib
import hmac
import secrets
import time
from pathlib import Path
from fastapi import HTTPException

COMMON = frozenset(Path(__file__).with_name('resources').joinpath('common-passwords.txt').read_text('utf-8').splitlines())


def check_password(password):
    if len(password) < 15 or len(password) > 128 or password.casefold() in COMMON:
        raise HTTPException(400, 'Mật khẩu cần 15–128 ký tự và không thuộc danh sách mật khẩu phổ biến.')


def hash_password(password, salt=None):
    # ASVS 11.4.2: scrypt N=2^17, r=8, p=1; random 128-bit salt.
    salt = secrets.token_bytes(16) if salt is None else salt
    key = hashlib.scrypt(password.encode('utf-8'), salt=salt, n=131072, r=8, p=1, dklen=32, maxmem=256 * 1024 * 1024)
    return 'scrypt$' + salt.hex() + '$' + key.hex()


def verify_password(password, encoded):
    _, salt, _ = encoded.split('$')
    return hmac.compare_digest(hash_password(password, bytes.fromhex(salt)), encoded)


def token_hash(token):
    return hashlib.sha256(token.encode('ascii')).hexdigest()


def create_session(db, user_id, settings, guest=False):
    # ASVS 7.2.1–7.2.4: opaque CSPRNG session; only its digest is stored.
    token = secrets.token_urlsafe(32)
    current = time.time()
    db.execute('DELETE FROM sessions WHERE expires_at < ?', (current,))
    rows = db.execute('SELECT token_hash FROM sessions WHERE user_id=? ORDER BY last_seen DESC', (user_id,)).fetchall()
    for row in rows[4:]:  # at most five sessions per account
        db.execute('DELETE FROM sessions WHERE token_hash=?', (row['token_hash'],))
    lifetime = settings.guest_session_seconds if guest else settings.session_seconds
    db.execute('INSERT INTO sessions VALUES(?,?,?,?)', (token_hash(token), user_id, current + lifetime, current))
    return token


def rate_limit(db, key, limit, seconds):
    # ASVS 6.3.1/2.4.1: persistent limits; no trust in X-Forwarded-For.
    current = time.time()
    db.execute('DELETE FROM rate_limits WHERE reset_at < ?', (current,))
    row = db.execute('SELECT count,reset_at FROM rate_limits WHERE key=?', (key,)).fetchone()
    if row and row['count'] >= limit:
        return False
    db.execute('INSERT INTO rate_limits VALUES(?,1,?) ON CONFLICT(key) DO UPDATE SET count=count+1', (key, current + seconds))
    return True

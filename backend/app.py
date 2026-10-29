from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
import hashlib
import asyncio
import json
import logging
import re
import secrets
import sqlite3
import time

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator

from .config import Settings
from .database import Database, message_json, now
from .rag_client import ModelUnavailable, RagClient
from .security import check_password, create_session, hash_password, rate_limit, token_hash, verify_password
from .manage import backup

log = logging.getLogger('lawai')


class Input(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)


class Login(Input):
    username: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=128)
    guest_token: str | None = Field(default=None, pattern=r'^[A-Za-z0-9_-]{43}$')


class Register(Input):
    name: str = Field(min_length=2, max_length=100)
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=15, max_length=128)
    guest_token: str | None = Field(default=None, pattern=r'^[A-Za-z0-9_-]{43}$')

    @field_validator('email')
    @classmethod
    def email_format(cls, value):
        value = value.strip().casefold()
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', value):
            raise ValueError('Invalid email')
        return value


class Title(Input):
    title: str = Field(min_length=1, max_length=80)

    @field_validator('title')
    @classmethod
    def not_blank(cls, value):
        if not value.strip():
            raise ValueError('Blank title')
        return value.strip()


class Chat(Input):
    conversation_id: str = Field(min_length=1, max_length=100)
    request_id: str = Field(min_length=1, max_length=100, pattern=r'^[a-zA-Z0-9_-]+$')
    message: str = Field(min_length=1, max_length=16000)

    @field_validator('message')
    @classmethod
    def not_blank(cls, value):
        if not value.strip():
            raise ValueError('Blank message')
        return value


class Feedback(Input):
    conversation_id: str = Field(max_length=100)
    message_id: str = Field(max_length=100)
    rating: Literal['helpful', 'unhelpful']


class ChangePassword(Input):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=15, max_length=128)


def create_app(settings=None, rag=None):
    settings = settings or Settings()
    db = Database(settings.database)
    rag = rag or RagClient(settings)
    dummy_password = hash_password(secrets.token_urlsafe(32))

    @asynccontextmanager
    async def lifespan(app):
        db.initialize()
        def snapshot():
            stamp = now().replace(':', '').replace('.', '')
            backup(settings.database, settings.database.parent / 'backups' / (stamp + '.sqlite3'))
        await asyncio.to_thread(snapshot)
        async def daily_backup():
            while True:
                await asyncio.sleep(86400)
                try:
                    await asyncio.to_thread(snapshot)
                except Exception as error:
                    log.error('Database backup failed: %s', type(error).__name__)
        backup_task = asyncio.create_task(daily_backup())
        # ASVS 15.2.2: bounded parallel work; max_pending includes running + waiting.
        pool = ThreadPoolExecutor(max_workers=settings.max_concurrent, thread_name_prefix='lawai-inference')
        app.state.pool = pool
        # Resume durable requests in FIFO order without duplicating user messages.
        with db.connect() as con:
            pending = con.execute("SELECT a.conversation_id,a.id,u.content FROM messages a JOIN messages u ON u.conversation_id=a.conversation_id AND u.request_id=a.request_id AND u.role='user' WHERE a.role='assistant' AND a.status='processing' ORDER BY a.seq").fetchall()
        for item in pending:
            pool.submit(generate, item['conversation_id'], item['id'], item['content'])
        try:
            yield
        finally:
            backup_task.cancel()
            pool.shutdown(wait=True)
            await asyncio.to_thread(snapshot)

    app = FastAPI(title='LAW.AI', lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.database = db
    app.state.rag = rag
    app.add_middleware(CORSMiddleware, allow_origins=list(settings.origins), allow_credentials=False,
                       allow_methods=['GET', 'POST', 'PATCH', 'DELETE', 'OPTIONS'],
                       allow_headers=['Authorization', 'Content-Type'], expose_headers=['Retry-After'])

    @app.middleware('http')
    async def protections(request, call_next):
        path = request.url.path
        if path.startswith('/api/'):
            origin = request.headers.get('origin')
            if origin and origin not in settings.origins:
                return JSONResponse({'message': 'Nguồn truy cập không được phép.'}, 403)
            if request.method in ('POST', 'PATCH') and path != '/api/auth/logout':
                if request.headers.get('content-type', '').split(';')[0].strip() != 'application/json':
                    return JSONResponse({'message': 'Cần gửi dữ liệu JSON.'}, 415)
                chunks = []
                total = 0
                async for chunk in request.stream():
                    total += len(chunk)
                    if total > 100000:
                        return JSONResponse({'message': 'Yêu cầu quá lớn.'}, 413)
                    chunks.append(chunk)
                request._body = b''.join(chunks)
        response = await call_next(request)
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'no-referrer'
        if path.startswith('/api/'):
            # ASVS 14.3.2: authenticated responses must never be cached.
            response.headers['Cache-Control'] = 'no-store'
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request, error):
        # Do not echo validation input, especially submitted passwords.
        return JSONResponse({'message': 'Dữ liệu chưa hợp lệ. Kiểm tra định dạng và độ dài các trường.'}, 400)

    @app.exception_handler(Exception)
    async def unexpected(request, error):
        log.error('Unexpected request failure: %s', type(error).__name__)
        return JSONResponse({'message': 'Máy chủ gặp sự cố. Vui lòng thử lại.'}, 500, headers={'Cache-Control': 'no-store'})

    def bearer(request):
        header = request.headers.get('authorization', '')
        if not re.fullmatch(r'Bearer [A-Za-z0-9_-]{43}', header):
            raise HTTPException(401, 'Cần đăng nhập.')
        return header[7:]

    def user(request: Request):
        digest = token_hash(bearer(request))
        with db.connect(write=True) as con:
            row = con.execute('SELECT u.id,u.name,u.email,u.is_guest,s.expires_at,s.last_seen FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=?', (digest,)).fetchone()
            current = time.time()
            idle = settings.guest_session_seconds if row and row['is_guest'] else settings.idle_seconds
            if not row or row['expires_at'] <= current or row['last_seen'] < current - idle:
                raise HTTPException(401, 'Phiên đăng nhập hết hạn.')
            con.execute('UPDATE sessions SET last_seen=? WHERE token_hash=?', (current, digest))
            return dict(**{k: row[k] for k in ('id', 'name', 'email')}, is_guest=bool(row['is_guest']))

    def throttle(request, action, limit, seconds=900, account=''):
        ip = request.client.host if request.client else 'unknown'
        key = action + ':' + hashlib.sha256((ip + ':' + account).encode()).hexdigest()
        with db.connect(write=True) as con:
            allowed = rate_limit(con, key, limit, seconds)
        if not allowed:
            raise HTTPException(429, 'Bạn thao tác quá nhanh. Hãy thử lại sau.', headers={'Retry-After': str(seconds)})

    def owned(con, conversation_id, owner, archived=False):
        # ASVS 8.2.2/8.3.1: scope every object access by authenticated owner.
        row = con.execute('SELECT * FROM conversations WHERE id=? AND user_id=?', (conversation_id, owner)).fetchone()
        if not row or (row['archived_at'] and not archived):
            raise HTTPException(404, 'Không tìm thấy hội thoại.')
        return row

    def serialized_message(con, row):
        ahead = None
        if row['status'] == 'processing' and not row['started_at']:
            ahead = con.execute("SELECT count(*) FROM messages WHERE status='processing' AND seq < ?", (row['seq'],)).fetchone()[0]
        return message_json(row, ahead)

    def envelope(con, conversation_id, message_id):
        row = con.execute('SELECT * FROM messages WHERE id=? AND conversation_id=?', (message_id, conversation_id)).fetchone()
        return dict(conversation_id=conversation_id, message=serialized_message(con, row))

    def claim_guest_history(con, guest_token, account_id):
        if not guest_token:
            return
        # ASVS 8.2.2/7.2.4: only possession of a valid guest session grants transfer.
        guest = con.execute('SELECT u.id,s.expires_at,s.last_seen FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND u.is_guest=1', (token_hash(guest_token),)).fetchone()
        current = time.time()
        if guest and guest['expires_at'] > current and guest['last_seen'] > current - settings.guest_session_seconds:
            con.execute('UPDATE conversations SET user_id=? WHERE user_id=?', (account_id, guest['id']))
            con.execute('DELETE FROM sessions WHERE user_id=?', (guest['id'],))
            db.audit(con, 'guest_history_claimed', account_id, guest['id'])

    @app.post('/api/auth/guest', status_code=201)
    def guest_session(request: Request):
        throttle(request, 'guest-session', 120, 3600)
        guest_id = secrets.token_hex(16)
        with db.connect(write=True) as con:
            con.execute('INSERT INTO users(id,name,email,password_hash,created_at,is_guest) VALUES(?,?,?,?,?,1)',
                        (guest_id, 'Khách', guest_id + '@guest.invalid', '!guest-no-password', now()))
            token = create_session(con, guest_id, settings, guest=True)
        return dict(guest_id=guest_id, access_token=token, user=None)

    @app.get('/api/health')
    def health():
        return {'status': 'ok', 'model': settings.model, 'rag_ready': rag.health()}

    @app.post('/api/auth/register', status_code=201)
    def register(payload: Register, request: Request):
        throttle(request, 'register', 10, 3600)
        if not settings.registration or (settings.allowed_emails and payload.email not in settings.allowed_emails):
            raise HTTPException(403, 'Tài khoản này chưa được mở đăng ký. Liên hệ người quản lý nhóm.')
        if len(payload.name.strip()) < 2:
            raise HTTPException(400, 'Họ tên cần ít nhất 2 ký tự.')
        check_password(payload.password)
        encoded = hash_password(payload.password)
        result = dict(id=secrets.token_hex(16), name=payload.name.strip(), email=payload.email)
        with db.connect(write=True) as con:
            try:
                con.execute('INSERT INTO users(id,name,email,password_hash,created_at) VALUES(?,?,?,?,?)', (result['id'], result['name'], result['email'], encoded, now()))
            except sqlite3.IntegrityError:
                raise HTTPException(400, 'Không thể tạo tài khoản với thông tin này. Thử đăng nhập hoặc liên hệ quản lý.') from None
            claim_guest_history(con, payload.guest_token, result['id'])
            token = create_session(con, result['id'], settings)
            db.audit(con, 'register', result['id'])
        return dict(user=result, access_token=token)

    @app.post('/api/auth/login')
    def login(payload: Login, request: Request):
        email = payload.username.strip().casefold()
        throttle(request, 'login-global', 60)
        throttle(request, 'login', 10, account=email)
        with db.connect() as con:
            row = con.execute('SELECT * FROM users WHERE email=? AND is_guest=0', (email,)).fetchone()
        valid = verify_password(payload.password, row['password_hash'] if row else dummy_password)
        with db.connect(write=True) as con:
            db.audit(con, 'login_success' if row and valid else 'login_failure', row['id'] if row else None)
            if row and valid:
                claim_guest_history(con, payload.guest_token, row['id'])
                token = create_session(con, row['id'], settings)
        if not row or not valid:
            raise HTTPException(401, 'Email hoặc mật khẩu chưa đúng.')
        return dict(user={k: row[k] for k in ('id', 'name', 'email')}, access_token=token)

    @app.get('/api/auth/me')
    def me(owner=Depends(user)):
        if owner['is_guest']:
            return dict(user=None, guest_id=owner['id'])
        return {'user': {k: owner[k] for k in ('id', 'name', 'email')}}

    @app.post('/api/auth/logout')
    def logout(request: Request, owner=Depends(user)):
        # ASVS 7.4.1: invalidate the actual server-side session.
        with db.connect(write=True) as con:
            con.execute('DELETE FROM sessions WHERE token_hash=?', (token_hash(bearer(request)),))
            db.audit(con, 'logout', owner['id'])
        return {'ok': True}

    @app.post('/api/auth/password')
    def change_password(payload: ChangePassword, request: Request, owner=Depends(user)):
        if owner['is_guest']:
            raise HTTPException(403, 'Chỉ tài khoản đã đăng ký mới có mật khẩu.')
        throttle(request, 'password', 5, account=owner['id'])
        check_password(payload.new_password)
        with db.connect() as con:
            row = con.execute('SELECT password_hash FROM users WHERE id=?', (owner['id'],)).fetchone()
        if not verify_password(payload.current_password, row['password_hash']):
            raise HTTPException(400, 'Mật khẩu hiện tại chưa đúng.')
        encoded = hash_password(payload.new_password)
        with db.connect(write=True) as con:
            con.execute('UPDATE users SET password_hash=? WHERE id=?', (encoded, owner['id']))
            con.execute('DELETE FROM sessions WHERE user_id=?', (owner['id'],))
            token = create_session(con, owner['id'], settings)
            db.audit(con, 'password_changed', owner['id'])
        return dict(user=owner, access_token=token)

    @app.get('/api/conversations')
    def list_conversations(limit: int = 100, offset: int = 0, owner=Depends(user)):
        if not 1 <= limit <= 100 or offset < 0:
            raise HTTPException(400, 'Phân trang không hợp lệ.')
        with db.connect() as con:
            rows = con.execute('SELECT id,title,title_edited,created_at,updated_at FROM conversations WHERE user_id=? AND archived_at IS NULL ORDER BY updated_at DESC,id DESC LIMIT ? OFFSET ?', (owner['id'], limit + 1, offset)).fetchall()
        return dict(conversations=[dict(dict(x), title_edited=bool(x['title_edited'])) for x in rows[:limit]], next_offset=offset + limit if len(rows) > limit else None)

    @app.post('/api/conversations', status_code=201)
    def new_conversation(payload: Title, request: Request, owner=Depends(user)):
        throttle(request, 'new-conversation', 120, 3600, owner['id'])
        timestamp = now()
        row = dict(id=secrets.token_hex(16), title=payload.title, created_at=timestamp, updated_at=timestamp, messages=[])
        with db.connect(write=True) as con:
            con.execute('INSERT INTO conversations(id,user_id,title,created_at,updated_at) VALUES(?,?,?,?,?)', (row['id'], owner['id'], row['title'], timestamp, timestamp))
        return row

    @app.get('/api/conversations/{conversation_id}')
    def get_conversation(conversation_id: str, owner=Depends(user)):
        with db.connect() as con:
            row = owned(con, conversation_id, owner['id'])
            messages = con.execute('SELECT * FROM messages WHERE conversation_id=? ORDER BY seq', (conversation_id,)).fetchall()
            result = [serialized_message(con, x) for x in messages]
        return dict(**{k: row[k] for k in ('id', 'title', 'created_at', 'updated_at')}, title_edited=bool(row['title_edited']), messages=result)

    @app.patch('/api/conversations/{conversation_id}')
    def rename(conversation_id: str, payload: Title, owner=Depends(user)):
        with db.connect(write=True) as con:
            owned(con, conversation_id, owner['id'])
            con.execute('UPDATE conversations SET title=?,title_edited=1,updated_at=? WHERE id=?', (payload.title, now(), conversation_id))
        return {'ok': True}

    @app.delete('/api/conversations/{conversation_id}')
    def archive(conversation_id: str, owner=Depends(user)):
        with db.connect(write=True) as con:
            owned(con, conversation_id, owner['id'])
            con.execute('UPDATE conversations SET archived_at=? WHERE id=?', (now(), conversation_id))
            db.audit(con, 'conversation_archived', owner['id'], conversation_id)
        return {'ok': True}

    def generate(conversation_id, assistant_id, question):
        try:
            with db.connect(write=True) as con:
                con.execute('UPDATE messages SET started_at=? WHERE id=?', (now(), assistant_id))
            with db.connect() as con:
                row = con.execute('SELECT seq FROM messages WHERE id=?', (assistant_id,)).fetchone()
                history = con.execute("SELECT role,content FROM messages WHERE conversation_id=? AND seq < ? AND status='complete' ORDER BY seq DESC LIMIT 40", (conversation_id, row['seq'] - 1)).fetchall()
            # Keep all stored history; only bound the inference context, newest first.
            selected, characters = [], 0
            byte_budget = 200000 - len(question.encode('utf-8'))
            for item in history:
                encoded_size = len(item['content'].encode('utf-8'))
                if characters + len(item['content']) > 95000 or encoded_size > byte_budget:
                    break
                selected.append(dict(item))
                characters += len(item['content'])
                byte_budget -= encoded_size
            answer, metadata = rag.answer(question, list(reversed(selected)))
            if not isinstance(answer, str) or not answer.strip():
                raise ModelUnavailable('Dịch vụ AI trả về nội dung trống.')
            with db.connect(write=True) as con:
                con.execute("UPDATE messages SET content=?,status='complete',metadata=?,error_message=NULL,completed_at=? WHERE id=?", (answer, json.dumps(metadata, ensure_ascii=False), now(), assistant_id))
                con.execute('UPDATE conversations SET updated_at=? WHERE id=?', (now(), conversation_id))
        except Exception as error:
            public = str(error) if isinstance(error, ModelUnavailable) else 'Không xử lý được câu hỏi. Nội dung đã được lưu để bạn thử lại.'
            log.warning('Inference failed for message %s: %s', assistant_id, type(error).__name__)
            with db.connect(write=True) as con:
                con.execute("UPDATE messages SET status='error',error_message=?,completed_at=? WHERE id=?", (public, now(), assistant_id))

    @app.post('/api/chat', status_code=202)
    def chat(payload: Chat, request: Request, owner=Depends(user)):
        throttle(request, 'chat', 60, 3600, owner['id'])
        if owner['is_guest']:
            throttle(request, 'guest-chat-ip', 120, 3600)
        with db.connect(write=True) as con:
            owned(con, payload.conversation_id, owner['id'])
            existing = con.execute("SELECT * FROM messages WHERE conversation_id=? AND request_id=? AND role='assistant'", (payload.conversation_id, payload.request_id)).fetchone()
            if existing:
                question = con.execute("SELECT content FROM messages WHERE conversation_id=? AND request_id=? AND role='user'", (payload.conversation_id, payload.request_id)).fetchone()
                if question['content'] != payload.message:
                    raise HTTPException(409, 'Mã yêu cầu đã được dùng cho nội dung khác.')
                return envelope(con, payload.conversation_id, existing['id'])
            busy = con.execute("SELECT count(*) FROM messages m JOIN conversations c ON c.id=m.conversation_id WHERE c.user_id=? AND m.status='processing'", (owner['id'],)).fetchone()[0]
            if busy:
                raise HTTPException(409, 'Bạn còn một câu hỏi đang xử lý. Hãy chờ trả lời rồi gửi tiếp.')
            if con.execute("SELECT count(*) FROM messages WHERE status='processing'").fetchone()[0] >= settings.max_pending:
                raise HTTPException(429, 'Hàng đợi đang đầy. Hãy thử lại sau.', headers={'Retry-After': '30'})
            timestamp, assistant_id = now(), secrets.token_hex(16)
            # ASVS 1.2.4: bound parameters; question + pending answer committed atomically.
            con.execute('INSERT INTO messages(id,conversation_id,role,content,status,created_at,request_id) VALUES(?,?,?,?,?,?,?)', (secrets.token_hex(16), payload.conversation_id, 'user', payload.message, 'complete', timestamp, payload.request_id))
            con.execute('INSERT INTO messages(id,conversation_id,role,content,status,created_at,request_id) VALUES(?,?,?,?,?,?,?)', (assistant_id, payload.conversation_id, 'assistant', '', 'processing', timestamp, payload.request_id))
            con.execute('UPDATE conversations SET updated_at=? WHERE id=?', (timestamp, payload.conversation_id))
            result = envelope(con, payload.conversation_id, assistant_id)
        # Work outlives browser disconnects; queue is bounded before submission.
        app.state.pool.submit(generate, payload.conversation_id, assistant_id, payload.message)
        return result

    @app.get('/api/chat/{message_id}')
    def chat_result(message_id: str, owner=Depends(user)):
        with db.connect() as con:
            row = con.execute("SELECT m.* FROM messages m JOIN conversations c ON c.id=m.conversation_id WHERE m.id=? AND m.role='assistant' AND c.user_id=? AND c.archived_at IS NULL", (message_id, owner['id'])).fetchone()
            if not row:
                raise HTTPException(404, 'Không tìm thấy câu trả lời.')
            return dict(conversation_id=row['conversation_id'], message=serialized_message(con, row))

    @app.post('/api/feedback')
    def feedback(payload: Feedback, owner=Depends(user)):
        with db.connect(write=True) as con:
            owned(con, payload.conversation_id, owner['id'])
            cursor = con.execute("UPDATE messages SET feedback=? WHERE id=? AND conversation_id=? AND role='assistant' AND status='complete'", (payload.rating, payload.message_id, payload.conversation_id))
            if not cursor.rowcount:
                raise HTTPException(404, 'Không tìm thấy câu trả lời.')
        return {'ok': True}

    # Only built frontend assets are public: never mount the repository or data root.
    if (settings.dist / 'assets').is_dir():
        app.mount('/assets', StaticFiles(directory=settings.dist / 'assets'), name='assets')

    @app.get('/{path:path}')
    def frontend(path: str):
        if path in ('', 'chat', 'settings', 'login', 'register') or re.fullmatch(r'chat/[a-zA-Z0-9_-]{1,100}', path):
            target = settings.dist / 'index.html'
        elif path == 'favicon.svg':
            target = settings.dist / 'favicon.svg'
        else:
            raise HTTPException(404, 'Không tìm thấy.')
        if not target.is_file():
            raise HTTPException(503, 'Chưa build giao diện. Chạy npm run build.')
        return FileResponse(target, headers={'Cache-Control': 'no-store'})

    return app


app = create_app()

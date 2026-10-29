from dataclasses import replace
import json
import threading
import time

import pytest
from fastapi.testclient import TestClient

from backend.app import create_app
from backend.config import Settings
from backend.rag_client import ModelUnavailable


class FakeRag:
    def __init__(self):
        self.calls = []
        self.release = threading.Event()
        self.release.set()
        self.fail = False

    def health(self):
        return True

    def answer(self, question, history):
        self.calls.append((question, history))
        assert self.release.wait(10)
        if self.fail:
            raise ModelUnavailable('Dịch vụ AI chưa sẵn sàng.')
        return 'Trả lời: ' + question, dict(sources=[dict(title='Điều 17', article='17')], quality=dict(nic_model_used='nic-luat-lao-dong-5278:latest'))


@pytest.fixture
def service(tmp_path):
    # These original timing/FIFO tests explicitly exercise a single-worker configuration.
    settings = replace(Settings(), database=tmp_path / 'history.sqlite3', max_concurrent=1)
    rag = FakeRag()
    app = create_app(settings, rag)
    with TestClient(app) as client:
        yield client, app, rag, settings


def account(client, email='first@example.test'):
    response = client.post('/api/auth/register', json=dict(name='Thành viên thử', email=email, password='A unique testing passphrase 2026!'))
    assert response.status_code == 201, response.text
    data = response.json()
    return dict(Authorization='Bearer ' + data['access_token']), data['user']


def conversation(client, headers):
    response = client.post('/api/conversations', headers=headers, json=dict(title='Thử hội thoại'))
    assert response.status_code == 201
    return response.json()['id']


def wait(client, headers, message_id):
    for _ in range(200):
        response = client.get('/api/chat/' + message_id, headers=headers)
        assert response.status_code == 200
        if response.json()['message']['status'] != 'processing':
            return response.json()
        time.sleep(.01)
    raise AssertionError('Result never completed')


def test_auth_ownership_and_logout(service):
    client, app, rag, _ = service
    first, who = account(client)
    second, _ = account(client, 'second@example.test')
    cid = conversation(client, first)
    assert client.get('/api/conversations').status_code == 401
    assert client.get('/api/conversations/' + cid, headers=second).status_code == 404
    assert client.patch('/api/conversations/' + cid, headers=second, json=dict(title='Stolen')).status_code == 404
    assert client.delete('/api/conversations/' + cid, headers=second).status_code == 404
    assert client.post('/api/chat', headers=second, json=dict(conversation_id=cid, request_id='steal', message='read it')).status_code == 404
    assert client.get('/api/conversations', headers=second).json()['conversations'] == []
    with app.state.database.connect() as db:
        row = db.execute('SELECT * FROM users WHERE id=?', (who['id'],)).fetchone()
        assert row['password_hash'].startswith('scrypt$')
        assert 'passphrase' not in row['password_hash']
        assert db.execute('SELECT token_hash FROM sessions LIMIT 1').fetchone()[0] != first['Authorization'][7:]
    assert client.post('/api/auth/logout', headers=first).status_code == 200
    assert client.get('/api/auth/me', headers=first).status_code == 401
    assert client.post('/api/auth/login', json=dict(username=who['email'], password='wrong')).status_code == 401


def test_persistent_history_followup_idempotency_feedback_and_archive(service):
    client, app, rag, settings = service
    headers, who = account(client)
    cid = conversation(client, headers)
    payload = dict(conversation_id=cid, request_id='turn-one', message="Công ty giữ bằng gốc; ' OR 1=1 --")
    response = client.post('/api/chat', headers=headers, json=payload)
    mid = response.json()['message']['id']
    assert wait(client, headers, mid)['message']['content'].startswith('Trả lời:')
    assert client.post('/api/chat', headers=headers, json=payload).json()['message']['id'] == mid
    assert len(rag.calls) == 1
    assert client.post('/api/chat', headers=headers, json={**payload, 'message': 'different'}).status_code == 409
    second = client.post('/api/chat', headers=headers, json={**payload, 'request_id': 'turn-two', 'message': 'Tôi nên yêu cầu trả lại thế nào?'}).json()
    wait(client, headers, second['message']['id'])
    assert [x['role'] for x in rag.calls[1][1]] == ['user', 'assistant']
    assert payload['message'] == rag.calls[1][1][0]['content']
    assert client.post('/api/feedback', headers=headers, json=dict(conversation_id=cid, message_id=mid, rating='helpful')).status_code == 200
    history = client.get('/api/conversations/' + cid, headers=headers).json()
    assert len(history['messages']) == 4
    assert history['messages'][1]['feedback'] == 'helpful'
    with TestClient(create_app(settings, FakeRag())) as restarted:
        restored = restarted.get('/api/conversations/' + cid, headers=headers).json()
        assert restored['messages'] == history['messages']
    assert client.delete('/api/conversations/' + cid, headers=headers).status_code == 200
    assert client.get('/api/conversations', headers=headers).json()['conversations'] == []
    with app.state.database.connect() as db:
        assert db.execute('SELECT count(*) FROM messages WHERE conversation_id=?', (cid,)).fetchone()[0] == 4
        assert db.execute('SELECT archived_at FROM conversations WHERE id=?', (cid,)).fetchone()[0]


def test_background_disconnect_and_isolation(service):
    client, app, rag, _ = service
    headers, _ = account(client)
    second, _ = account(client, 'another@example.test')
    cid = conversation(client, headers)
    rag.release.clear()
    data = client.post('/api/chat', headers=headers, json=dict(conversation_id=cid, request_id='background', message='Câu hỏi còn đang xử lý')).json()
    mid = data['message']['id']
    assert data['message']['status'] == 'processing'
    assert client.get('/api/chat/' + mid, headers=second).status_code == 404
    assert len(client.get('/api/conversations/' + cid, headers=headers).json()['messages']) == 2
    assert client.post('/api/chat', headers=headers, json=dict(conversation_id=cid, request_id='second', message='Overlap')).status_code == 409
    # No HTTP request needs to remain open while the worker finishes.
    rag.release.set()
    assert wait(client, headers, mid)['message']['status'] == 'complete'


def test_error_preserves_question_and_retry(service):
    client, app, rag, _ = service
    headers, _ = account(client)
    cid = conversation(client, headers)
    rag.fail = True
    payload = dict(conversation_id=cid, request_id='fail', message='Câu hỏi cần được giữ')
    mid = client.post('/api/chat', headers=headers, json=payload).json()['message']['id']
    assert wait(client, headers, mid)['message']['status'] == 'error'
    rag.fail = False
    retry = client.post('/api/chat', headers=headers, json={**payload, 'request_id': 'retry'}).json()
    assert wait(client, headers, retry['message']['id'])['message']['status'] == 'complete'
    assert len(client.get('/api/conversations/' + cid, headers=headers).json()['messages']) == 4


def test_validation_origins_no_static_secrets_and_rate_limits(service):
    client, app, rag, _ = service
    assert client.post('/api/auth/register', json=dict(name='A', email='no', password='short')).status_code == 400
    response = client.post('/api/auth/login', json=dict(username='bad', password='SENSITIVE', unexpected=True))
    assert response.status_code == 400
    assert 'SENSITIVE' not in response.text
    assert client.post('/api/auth/login', content='{}', headers={'Content-Type': 'text/plain'}).status_code == 415
    assert client.post('/api/auth/login', content='x' * 100001, headers={'Content-Type': 'application/json'}).status_code == 413
    assert client.get('/api/health', headers={'Origin': 'https://untrusted.test'}).status_code == 403
    preflight = client.options('/api/auth/login', headers={'Origin': 'https://lawai-eight.vercel.app', 'Access-Control-Request-Method': 'POST', 'Access-Control-Request-Headers': 'content-type'})
    assert preflight.status_code == 200
    for path in ('/.env', '/backend/data/lawai.sqlite3', '/.git/config', '/docs', '/api/unknown'):
        assert client.get(path).status_code == 404
    for _ in range(10):
        assert client.post('/api/auth/login', json=dict(username='missing@example.test', password='wrong')).status_code == 401
    assert client.post('/api/auth/login', json=dict(username='missing@example.test', password='wrong')).status_code == 429


def test_password_change_revokes_all_previous_sessions(service):
    client, app, rag, _ = service
    headers, who = account(client)
    response = client.post('/api/auth/password', headers=headers, json=dict(current_password='A unique testing passphrase 2026!', new_password='A completely new passphrase 2026!'))
    assert response.status_code == 200
    assert client.get('/api/auth/me', headers=headers).status_code == 401
    assert client.get('/api/auth/me', headers={'Authorization': 'Bearer ' + response.json()['access_token']}).status_code == 200


def test_all_conversations_paginate_and_renames_persist(service):
    client, app, rag, _ = service
    headers, who = account(client)
    with app.state.database.connect(write=True) as db:
        for index in range(105):
            db.execute('INSERT INTO conversations(id,user_id,title,created_at,updated_at) VALUES(?,?,?,?,?)', (f'conversation-{index}', who['id'], f'Lịch sử {index}', '2026-10-29', '2026-10-29'))
    first = client.get('/api/conversations', headers=headers).json()
    second = client.get('/api/conversations?offset=100', headers=headers).json()
    assert len(first['conversations']) == 100
    assert first['next_offset'] == 100
    assert len(second['conversations']) == 5 and second['next_offset'] is None
    assert len({c['id'] for c in first['conversations'] + second['conversations']}) == 105
    assert client.patch('/api/conversations/conversation-0', headers=headers, json=dict(title='Tên đã sửa')).status_code == 200
    item = client.get('/api/conversations/conversation-0', headers=headers).json()
    assert item['title_edited'] is True and item['title'] == 'Tên đã sửa'


def test_startup_recovers_interrupted_message_without_loss(service):
    client, app, rag, settings = service
    headers, who = account(client)
    cid = conversation(client, headers)
    with app.state.database.connect(write=True) as db:
        db.execute('INSERT INTO messages(id,conversation_id,role,content,status,created_at) VALUES(?,?,?,?,?,?)', ('question', cid, 'user', 'Câu hỏi trước khi tắt máy', 'complete', '2026-10-29'))
        db.execute('INSERT INTO messages(id,conversation_id,role,content,status,created_at) VALUES(?,?,?,?,?,?)', ('unfinished', cid, 'assistant', '', 'processing', '2026-10-29'))
    with TestClient(create_app(settings, FakeRag())) as restarted:
        messages = restarted.get('/api/conversations/' + cid, headers=headers).json()['messages']
        assert len(messages) == 2 and messages[0]['content'] == 'Câu hỏi trước khi tắt máy'
        assert messages[1]['status'] == 'error' and 'khởi động lại' in messages[1]['error_message']


def test_restart_resumes_saved_pending_without_duplicate_messages(tmp_path):
    from backend.database import Database, now
    settings = replace(Settings(), database=tmp_path / 'resume.sqlite3', max_concurrent=1)
    rag = FakeRag()
    with TestClient(create_app(settings, rag)) as client:
        headers, _ = account(client)
        cid = conversation(client, headers)
    db = Database(settings.database)
    with db.connect(write=True) as con:
        for i in range(2):
            request_id = 'interrupted-' + str(i)
            for role in ('user', 'assistant'):
                con.execute('INSERT INTO messages(id,conversation_id,role,content,status,created_at,request_id,started_at) VALUES(?,?,?,?,?,?,?,?)',
                    (role + str(i), cid, role, 'Question ' + str(i) if role == 'user' else '', 'complete' if role == 'user' else 'processing', now(), request_id, now() if i == 0 and role == 'assistant' else None))
    with TestClient(create_app(settings, rag)) as client:
        for i in range(2):
            assert wait(client, headers, 'assistant' + str(i))['message']['status'] == 'complete'
    assert [q for q, _ in rag.calls] == ['Question 0', 'Question 1']
    with db.connect() as con:
        assert con.execute('SELECT count(*) FROM messages').fetchone()[0] == 4

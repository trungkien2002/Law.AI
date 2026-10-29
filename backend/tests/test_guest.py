from dataclasses import replace
from datetime import datetime, timedelta, timezone
import sqlite3
import time
from fastapi.testclient import TestClient
from backend.app import create_app
from backend.config import Settings
from backend.database import SCHEMA
from backend.security import hash_password
from backend.tests.test_api import service, FakeRag, account, conversation, wait


def guest(client):
    response = client.post('/api/auth/guest', json={})
    assert response.status_code == 201, response.text
    data = response.json()
    assert data['user'] is None and len(data['access_token']) == 43
    return {'Authorization': 'Bearer ' + data['access_token']}, data


def test_guest_can_chat_restore_and_keep_other_guests_private(service):
    client, app, rag, settings = service
    headers, session = guest(client)
    other, _ = guest(client)
    cid = conversation(client, headers)
    mid = client.post('/api/chat', headers=headers, json=dict(conversation_id=cid, request_id='guest-turn', message='Câu hỏi của khách')).json()['message']['id']
    result = wait(client, headers, mid)['message']
    assert result['status'] == 'complete' and result['duration_seconds'] >= 0
    assert client.get('/api/auth/me', headers=headers).json() == dict(user=None, guest_id=session['guest_id'])
    assert client.get('/api/conversations/' + cid, headers=other).status_code == 404
    assert client.get('/api/chat/' + mid, headers=other).status_code == 404
    assert client.post('/api/auth/password', headers=headers, json=dict(current_password='not-a-password', new_password='A brand new passphrase 2026!')).status_code == 403
    assert client.post('/api/feedback', headers=headers, json=dict(conversation_id=cid, message_id=mid, rating='helpful')).status_code == 200
    with TestClient(create_app(settings, FakeRag())) as restarted:
        assert len(restarted.get('/api/conversations/' + cid, headers=headers).json()['messages']) == 2
        assert restarted.get('/api/auth/me', headers=headers).json()['guest_id'] == session['guest_id']


def test_registration_claims_guest_history_and_revokes_old_capability(service):
    client, app, rag, settings = service
    headers, session = guest(client)
    cid = conversation(client, headers)
    archived = conversation(client, headers)
    client.delete('/api/conversations/' + archived, headers=headers)
    response = client.post('/api/auth/register', json=dict(name='Thành viên', email='joined@example.test', password='My new registered passphrase!', guest_token=session['access_token']))
    assert response.status_code == 201
    data = response.json()
    account_headers = {'Authorization': 'Bearer ' + data['access_token']}
    assert client.get('/api/conversations/' + cid, headers=account_headers).status_code == 200
    assert client.get('/api/conversations/' + cid, headers=headers).status_code == 401
    with app.state.database.connect() as db:
        assert db.execute('SELECT count(*) FROM conversations WHERE user_id=?', (data['user']['id'],)).fetchone()[0] == 2
        assert db.execute('SELECT is_guest FROM users WHERE id=?', (session['guest_id'],)).fetchone()[0] == 1


def test_login_merges_only_owned_guest_history_after_success(service):
    client, app, rag, _ = service
    member, _ = account(client)
    account_cid = conversation(client, member)
    anonymous, session = guest(client)
    guest_cid = conversation(client, anonymous)
    another, _ = guest(client)
    other_cid = conversation(client, another)
    payload = dict(username='first@example.test', password='wrong', guest_token=session['access_token'])
    assert client.post('/api/auth/login', json=payload).status_code == 401
    assert client.get('/api/conversations/' + guest_cid, headers=anonymous).status_code == 200
    payload['password'] = 'A unique testing passphrase 2026!'
    result = client.post('/api/auth/login', json=payload)
    assert result.status_code == 200
    joined = {'Authorization': 'Bearer ' + result.json()['access_token']}
    ids = {c['id'] for c in client.get('/api/conversations', headers=joined).json()['conversations']}
    assert ids == {account_cid, guest_cid}
    assert client.get('/api/conversations/' + other_cid, headers=joined).status_code == 404
    assert client.get('/api/auth/me', headers=anonymous).status_code == 401


def test_guest_queue_reports_real_phase_elapsed_and_completion(service):
    client, app, rag, _ = service
    one, _ = guest(client)
    two, _ = guest(client)
    rag.release.clear()
    cid1, cid2 = conversation(client, one), conversation(client, two)
    mid1 = client.post('/api/chat', headers=one, json=dict(conversation_id=cid1, request_id='first', message='Câu thứ nhất')).json()['message']['id']
    for _ in range(100):
        running = client.get('/api/chat/' + mid1, headers=one).json()['message']
        if running['processing']['phase'] == 'generating':
            break
        time.sleep(.01)
    assert running['processing']['started_at'] and running['processing']['thinking_supported'] is False
    mid2 = client.post('/api/chat', headers=two, json=dict(conversation_id=cid2, request_id='second', message='Câu thứ hai')).json()['message']['id']
    with app.state.database.connect(write=True) as db:
        db.execute('UPDATE messages SET created_at=? WHERE id=?', ((datetime.now(timezone.utc) - timedelta(seconds=7)).isoformat(), mid2))
    queued = client.get('/api/chat/' + mid2, headers=two).json()['message']['processing']
    assert queued['phase'] == 'queued' and queued['queue_position'] >= 1 and queued['elapsed_seconds'] >= 7
    restored = client.get('/api/conversations/' + cid2, headers=two).json()['messages'][-1]
    assert restored['processing']['phase'] == 'queued'
    rag.release.set()
    assert wait(client, one, mid1)['message']['duration_seconds'] >= 0
    assert wait(client, two, mid2)['message']['duration_seconds'] >= 7


def test_account_session_cannot_claim_another_account(service):
    client, app, rag, _ = service
    owner, _ = account(client)
    cid = conversation(client, owner)
    response = client.post('/api/auth/register', json=dict(name='Another member', email='not-owner@example.test', password='Another strong passphrase!', guest_token=owner['Authorization'][7:]))
    assert response.status_code == 201
    other = {'Authorization': 'Bearer ' + response.json()['access_token']}
    assert client.get('/api/conversations/' + cid, headers=other).status_code == 404
    assert client.get('/api/conversations/' + cid, headers=owner).status_code == 200


def test_existing_database_migrates_without_losing_accounts_or_history(tmp_path):
    path = tmp_path / 'old.sqlite3'
    with sqlite3.connect(path) as db:
        db.executescript(SCHEMA)
        db.execute('INSERT INTO users VALUES(?,?,?,?,?)', ('old-user', 'Người dùng cũ', 'old@example.test', hash_password('An existing account passphrase!'), '2026-10-29'))
        db.execute('INSERT INTO conversations(id,user_id,title,created_at,updated_at) VALUES(?,?,?,?,?)', ('old-chat', 'old-user', 'Hội thoại cũ', '2026-10-29', '2026-10-29'))
        db.execute('INSERT INTO messages(id,conversation_id,role,content,status,created_at) VALUES(?,?,?,?,?,?)', ('old-message', 'old-chat', 'user', 'Nội dung cũ phải còn', 'complete', '2026-10-29'))
    settings = replace(Settings(), database=path)
    with TestClient(create_app(settings, FakeRag())) as client:
        response = client.post('/api/auth/login', json=dict(username='old@example.test', password='An existing account passphrase!'))
        assert response.status_code == 200
        headers = {'Authorization': 'Bearer ' + response.json()['access_token']}
        assert client.get('/api/conversations/old-chat', headers=headers).json()['messages'][0]['content'] == 'Nội dung cũ phải còn'

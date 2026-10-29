"""Use only the generated QA account; never print credentials or session tokens."""
from pathlib import Path
import json
import time
import argparse
import httpx

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--base', default='http://127.0.0.1:8000')
parser.add_argument('--conversation', required=True)
parser.add_argument('--minimum-messages', type=int, default=4)
args = parser.parse_args()
qa = json.loads((ROOT / 'backend/data/qa-session.json').read_text('utf-8-sig'))
with httpx.Client(base_url=args.base, timeout=30, trust_env=False) as client:
    response = client.post('/api/auth/login', json=dict(username=qa['email'], password=qa['password']))
    response.raise_for_status()
    client.headers['Authorization'] = 'Bearer ' + response.json()['access_token']
    for _ in range(120):
        response = client.get('/api/conversations/' + args.conversation)
        response.raise_for_status()
        history = response.json()
        if all(m['status'] != 'processing' for m in history['messages']):
            break
        time.sleep(2)
    assert len(history['messages']) >= args.minimum_messages
    answers = [m for m in history['messages'] if m['role'] == 'assistant']
    assert all(m['status'] == 'complete' and m['content'].strip() for m in answers)
    assert all(m['quality'].get('nic_model_used') == 'nic-luat-lao-dong-5278:latest' for m in answers)
    assert answers[-1]['sources']
    assert 'Nguồn do ứng dụng gắn' not in answers[-1]['content']
    assert client.get('/api/conversations').json()['conversations']
    assert client.post('/api/auth/logout').status_code == 200
    assert client.get('/api/auth/me').status_code == 401
report = dict(base=args.base, conversation_id=args.conversation, message_count=len(history['messages']),
              model='nic-luat-lao-dong-5278:latest', persistent_history=True,
              sources_present=True, logout_revoked=True, history=history)
folder = ROOT / 'output/verification'
folder.mkdir(parents=True, exist_ok=True)
filename = folder / (('live-public-' if args.base.startswith('https:') else 'live-local-') + args.conversation + '.json')
filename.write_text(json.dumps(report, ensure_ascii=False, indent=2), 'utf-8')
print(json.dumps({k: v for k, v in report.items() if k != 'history'}, ensure_ascii=False))

import threading
import time
from dataclasses import replace
from fastapi.testclient import TestClient
from backend.app import create_app
from backend.config import Settings
from backend.rag_client import ModelUnavailable

class BlockingRag:
    def __init__(self):
        self.guard=threading.Lock();self.release=threading.Event()
        self.active=0;self.peak=0;self.calls=[]
    def health(self):return True
    def answer(self,question,history):
        with self.guard:
            self.active+=1;self.peak=max(self.peak,self.active);self.calls.append(question)
        try:
            assert self.release.wait(15)
            if question=='fail':raise ModelUnavailable('Test inference failure')
            return 'Answer '+question,{'sources':[]}
        finally:
            with self.guard:self.active-=1

def test_five_inflight_sixth_queued_and_history_isolation(tmp_path):
    rag=BlockingRag()
    app=create_app(replace(Settings(),database=tmp_path/'parallel.sqlite3'),rag)
    with TestClient(app) as client:
        users=[]
        try:
            for i in range(6):
                token=client.post('/api/auth/guest',json={}).json()['access_token']
                headers={'Authorization':'Bearer '+token}
                cid=client.post('/api/conversations',headers=headers,json={'title':'parallel test'}).json()['id']
                body=dict(conversation_id=cid,request_id='request-'+str(i),message='fail' if i==0 else str(i))
                response=client.post('/api/chat',headers=headers,json=body)
                assert response.status_code==202
                users.append((headers,cid,body,response.json()['message']['id']))
            for _ in range(200):
                if rag.active==5:break
                time.sleep(.01)
            assert rag.active==5 and rag.peak==5
            messages=[client.get('/api/chat/'+mid,headers=h).json()['message'] for h,_,_,mid in users]
            assert all(m['processing']['started_at'] for m in messages[:5])
            assert messages[5]['processing']['phase']=='queued'
            assert messages[5]['processing']['started_at'] is None
            h,cid,body,mid=users[0]
            assert client.post('/api/chat',headers=h,json=body).json()['message']['id']==mid
            assert client.get('/api/chat/'+mid,headers=users[1][0]).status_code==404
        finally:rag.release.set()
        for h,cid,body,mid in users:
            for _ in range(300):
                m=client.get('/api/chat/'+mid,headers=h).json()['message']
                if m['status']!='processing':break
                time.sleep(.01)
            assert m['status']==('error' if body['message']=='fail' else 'complete')
            history=client.get('/api/conversations/'+cid,headers=h).json()['messages']
            assert len(history)==2 and history[0]['content']==body['message']
            if body['message']!='fail':assert history[1]['content']=='Answer '+body['message']
        assert len(rag.calls)==6 and rag.peak==5 and rag.active==0

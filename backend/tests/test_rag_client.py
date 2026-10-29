import httpx
import pytest
from backend.config import Settings
from backend.rag_client import RagClient, ModelUnavailable


def test_health_requires_actual_ollama_model_and_does_not_fallback(monkeypatch):
    original = httpx.Client
    available = []
    calls = []

    def handle(request):
        calls.append(str(request.url))
        if request.url.port == 11435:
            return httpx.Response(200, json=dict(generation_model='nic-luat-lao-dong-5278:latest'))
        return httpx.Response(200, json=dict(models=[dict(name=m) for m in available]))

    monkeypatch.setattr('backend.rag_client.httpx.Client', lambda **kw: original(transport=httpx.MockTransport(handle)))
    rag = RagClient(Settings())
    assert not rag.health()
    available.append('nic-luat-lao-dong-460:latest')
    with pytest.raises(ModelUnavailable):
        rag.answer('Câu hỏi', [])
    assert not any('/api/chat' in url for url in calls)
    available.append('nic-luat-lao-dong-5278:latest')
    assert rag.health()


def test_wrong_bridge_model_is_rejected_before_generation(monkeypatch):
    original = httpx.Client
    calls = []

    def handle(request):
        calls.append(str(request.url))
        return httpx.Response(200, json=dict(generation_model='nic-luat-lao-dong-460:latest'))

    monkeypatch.setattr('backend.rag_client.httpx.Client', lambda **kw: original(transport=httpx.MockTransport(handle)))
    with pytest.raises(ModelUnavailable):
        RagClient(Settings()).answer('Câu hỏi', [])
    assert len(calls) == 1 and calls[0] == 'http://127.0.0.1:11435/'

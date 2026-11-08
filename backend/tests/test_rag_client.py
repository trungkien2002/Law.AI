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


def test_document_identity_and_tool_provenance_are_preserved(monkeypatch):
    original = httpx.Client
    def handle(request):
        if request.url.path == '/':
            return httpx.Response(200, json=dict(generation_model='nic-luat-lao-dong-5278:latest'))
        if request.url.path == '/api/tags':
            return httpx.Response(200, json=dict(models=[dict(name='nic-luat-lao-dong-5278:latest')]))
        return httpx.Response(200, json=dict(message=dict(content='Kết quả phép tính.'), nic_model_called=False,
            nic_model_used=None, nic_sources=[dict(article='55', document_name='Nghị định 145/2020/NĐ-CP',
            document_number='145/2020/NĐ-CP', url='https://congbaocdn.chinhphu.vn/source.pdf')]))
    monkeypatch.setattr('backend.rag_client.httpx.Client', lambda **kw: original(transport=httpx.MockTransport(handle)))
    _, metadata = RagClient(Settings()).answer('Tính lương', [])
    assert metadata['sources'][0]['document_name'] == 'Nghị định 145/2020/NĐ-CP'
    assert metadata['sources'][0]['document_number'] == '145/2020/NĐ-CP'
    assert metadata['model'] is None
    assert metadata['quality']['nic_model_called'] is False


def test_generation_validation_failure_is_not_reported_as_capacity(monkeypatch):
    original = httpx.Client
    monkeypatch.setattr(RagClient, 'health', lambda self: True)
    monkeypatch.setattr('backend.rag_client.httpx.Client', lambda **kw: original(transport=httpx.MockTransport(lambda request: httpx.Response(422, json={'code':'answer_validation_failed'}))))
    with pytest.raises(ModelUnavailable, match='kiểm tra nội dung và nguồn'):
        RagClient(Settings()).answer('Câu hỏi', [])

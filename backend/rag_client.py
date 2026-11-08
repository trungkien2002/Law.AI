import httpx


class ModelUnavailable(Exception):
    pass


class RagClient:
    def __init__(self, settings):
        self.settings = settings

    def health(self):
        try:
            with httpx.Client(trust_env=False, timeout=5) as client:
                r = client.get(self.settings.rag_url + '/')
                r.raise_for_status()
                status = r.json()
                if status.get('generation_model') != self.settings.model:
                    return False
                tags = client.get('http://127.0.0.1:11434/api/tags')
                tags.raise_for_status()
                return any(model.get('name') == self.settings.model for model in tags.json().get('models', []))
        except (httpx.HTTPError, ValueError):
            return False

    def answer(self, question, history):
        # Never substitute a different model or bypass the existing RAG pipeline.
        if not self.health():
            raise ModelUnavailable('Dịch vụ RAG chưa sẵn sàng hoặc đang chọn model khác.')
        payload = dict(model='nic-luat-lao-dong-rag:latest', stream=False,
                       messages=[*history, dict(role='user', content=question)])
        try:
            with httpx.Client(trust_env=False, timeout=httpx.Timeout(self.settings.rag_timeout, connect=5)) as client:
                r = client.post(self.settings.rag_url + '/api/chat', json=payload)
                r.raise_for_status()
                result = r.json()
        except httpx.HTTPStatusError as error:
            if error.response.status_code == 422:
                raise ModelUnavailable('AI chưa tạo được câu trả lời đạt kiểm tra nội dung và nguồn. Câu hỏi đã được lưu; bạn có thể thử lại.') from None
            if error.response.status_code == 429:
                raise ModelUnavailable('Các lượt xử lý AI đang đầy. Câu hỏi đã được lưu; bạn có thể thử lại sau.') from None
            raise ModelUnavailable('Dịch vụ AI chưa xử lý được câu hỏi. Câu hỏi vẫn được lưu.') from None
        except (httpx.HTTPError, ValueError):
            raise ModelUnavailable('Mất kết nối hoặc hết thời gian chờ dịch vụ AI. Câu hỏi vẫn được lưu.') from None
        message = result.get('message')
        if not isinstance(message, dict) or not isinstance(message.get('content'), str) or not message['content'].strip():
            raise ModelUnavailable('Dịch vụ AI trả về dữ liệu không hợp lệ.')
        if result.get('nic_model_used') not in (None, self.settings.model):
            raise ModelUnavailable('Dịch vụ trả lời bằng model khác cấu hình.')
        sources = []
        for source in result.get('nic_sources', []):
            if not isinstance(source, dict):
                continue
            sources.append(dict(document_name=source.get('document_name') or 'Bộ luật Lao động 2019',
                                document_number=source.get('document_number'), article=str(source.get('article', '')),
                                url=source.get('url'), title='Điều ' + str(source.get('article', ''))))
        # Full bridge metadata retained server-side; no technical notices appended to text.
        metadata = dict(sources=sources, quality={k: v for k, v in result.items() if k.startswith('nic_')},
                        model=result.get('nic_model_used') if 'nic_model_called' in result else self.settings.model,
                        done_reason=result.get('done_reason'))
        return message['content'], metadata

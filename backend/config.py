from dataclasses import dataclass, field
from pathlib import Path
import os
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Settings:
    database: Path = field(default_factory=lambda: Path(os.getenv('LAWAI_DATABASE', str(ROOT / 'backend/data/lawai.sqlite3'))).resolve())
    rag_url: str = field(default_factory=lambda: os.getenv('LAWAI_RAG_URL', 'http://127.0.0.1:11435').rstrip('/'))
    model: str = 'nic-luat-lao-dong-5278:latest'
    origins: tuple[str, ...] = field(default_factory=lambda: tuple(x.strip().rstrip('/') for x in os.getenv('LAWAI_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000,https://lawai-eight.vercel.app').split(',') if x.strip()))
    allowed_emails: frozenset[str] = field(default_factory=lambda: frozenset(x.strip().casefold() for x in os.getenv('LAWAI_ALLOWED_EMAILS', '').split(',') if x.strip()))
    registration: bool = field(default_factory=lambda: os.getenv('LAWAI_REGISTRATION', 'true').lower() == 'true')
    session_seconds: int = 7 * 86400
    idle_seconds: int = 86400
    guest_session_seconds: int = 365 * 86400
    max_pending: int = 30
    max_concurrent: int = 5
    rag_timeout: float = 210
    dist: Path = ROOT / 'dist'

    def __post_init__(self):
        # ASVS 13.2.4: model service is operator-configured and loopback-only.
        p = urlsplit(self.rag_url)
        if p.scheme != 'http' or p.hostname not in ('localhost', '127.0.0.1') or p.username or p.password or p.path or p.query or p.fragment:
            raise ValueError('LAWAI_RAG_URL must be an HTTP loopback origin, without a path.')
        if not self.origins or '*' in self.origins:
            raise ValueError('Explicit browser origins are required.')

from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Ensure backend/ is on sys.path
BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import get_settings
from app.core.security import rate_limiter, revoked_tokens
from app.database.connection import Base, get_db
from app.database.seed import seed_initial_data
from app.main import create_app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Provide an isolated FastAPI TestClient backed by a fresh temporary SQLite database."""
    db_file = tmp_path / "test_cafe.db"
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file}")
    monkeypatch.setenv("UPLOAD_DIR", str(upload_dir))
    monkeypatch.setenv("SECRET_KEY", "test-only-secret-key-at-least-32-chars")
    monkeypatch.setenv("ADMIN_EMAIL", "admin@cornercup.demo")
    monkeypatch.setenv("ADMIN_PASSWORD", "CornerCupDemo!2026")
    monkeypatch.setenv("RATE_LIMIT_LOGIN_MAX", "5")
    monkeypatch.setenv("RATE_LIMIT_FORM_MAX", "6")

    get_settings.cache_clear()
    rate_limiter.reset()
    revoked_tokens.reset()

    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
        future=True,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)
    Base.metadata.create_all(bind=engine)

    with TestingSessionLocal() as db:
        seed_initial_data(db)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app = create_app()
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    get_settings.cache_clear()
    rate_limiter.reset()
    revoked_tokens.reset()

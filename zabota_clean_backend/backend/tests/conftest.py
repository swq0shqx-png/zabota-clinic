import os
import tempfile
import pytest
from fastapi.testclient import TestClient

@pytest.fixture()
def client(monkeypatch):
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    monkeypatch.setenv("DATABASE_URL", "sqlite:///" + tmp.name.replace("\\", "/"))
    monkeypatch.setenv("ADMIN_USERNAME", "admin")
    monkeypatch.setenv("ADMIN_PASSWORD", "TestPassword123!")
    from app import database
    from app import main
    from app.models import Base
    # Rebuild engine against the isolated test database.
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    test_engine = create_engine("sqlite:///" + tmp.name.replace("\\", "/"),
                                connect_args={"check_same_thread": False})
    TestingSession = sessionmaker(bind=test_engine, autoflush=False, autocommit=False)
    database.engine = test_engine
    main.engine = test_engine
    database.SessionLocal = TestingSession
    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()
    main.app.dependency_overrides[database.get_db] = override_get_db
    with TestClient(main.app) as c:
        yield c
    main.app.dependency_overrides.clear()
    test_engine.dispose()
    try:
        os.unlink(tmp.name)
    except OSError:
        pass

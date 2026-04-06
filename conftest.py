import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.api.main import app, SESSION_STORE


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture(autouse=True)
def clear_session_store():
    SESSION_STORE.clear()
    yield
    SESSION_STORE.clear()
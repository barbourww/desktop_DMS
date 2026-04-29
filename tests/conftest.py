import os
import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture(scope="session", autouse=True)
def set_env_defaults():
    os.environ.setdefault("DMS_BASIC_USER", "admin")
    os.environ.setdefault("DMS_BASIC_PASS", "changeme")
    yield


@pytest.fixture
def client():
    app = create_app()
    with TestClient(app) as c:
        yield c


def auth():
    return (os.environ.get("DMS_BASIC_USER", "admin"), os.environ.get("DMS_BASIC_PASS", "changeme"))

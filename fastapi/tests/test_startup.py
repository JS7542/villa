from dataclasses import replace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import insert

from app.config import Settings
from app.db import make_engine, metadata, schedule_lock
from app.main import create_app


@pytest.fixture
def production(monkeypatch):
    for key, value in {
        "VILLA_ENV": "production",
        "VILLA_MAX_GUESTS": "6",
        "COOKIE_SECURE": "true",
        "BOOTSTRAP_ENABLED": "false",
        "BOOTSTRAP_LOGIN_ID": "",
        "BOOTSTRAP_PASSWORD": "",
    }.items():
        monkeypatch.setenv(key, value)
    return Settings()


@pytest.mark.parametrize(
    "key,value",
    [
        ("VILLA_ENV", "prod"),
        ("COOKIE_SECURE", "false"),
        ("VILLA_MAX_GUESTS", "0"),
        ("VILLA_MAX_GUESTS", "-1"),
        ("BOOTSTRAP_PASSWORD", "unused"),
    ],
)
def test_invalid_environment(production, monkeypatch, key, value):
    monkeypatch.setenv(key, value)
    with pytest.raises(ValueError, match=key):
        Settings()


@pytest.mark.parametrize("password", ["", "replace-with-an-admin-password"])
def test_invalid_bootstrap(production, password):
    with pytest.raises(ValueError, match="BOOTSTRAP_PASSWORD"):
        replace(
            production, bootstrap_enabled=True, bootstrap_login="admin", bootstrap_password=password
        )


def test_development(production):
    replace(production, environment="development", cookie_secure=False, max_guests=0)


def test_first_start_and_restart(production, tmp_path):
    settings = replace(production, database_url=f"sqlite:///{tmp_path}/test.db")
    engine = make_engine(settings.database_url)
    metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(insert(schedule_lock).values(id=1))
    engine.dispose()
    with pytest.raises(RuntimeError, match="Empty database"), TestClient(create_app(settings)):
        pass
    initial = replace(
        settings,
        bootstrap_enabled=True,
        bootstrap_login="admin",
        bootstrap_password="test-only-admin-123",
    )
    with TestClient(create_app(initial), base_url="https://testserver") as client:
        assert "secure" in client.get("/login").headers["set-cookie"].lower().split("; ")
    with TestClient(create_app(settings)) as client:
        assert client.get("/health/ready").json() == {"status": "UP"}

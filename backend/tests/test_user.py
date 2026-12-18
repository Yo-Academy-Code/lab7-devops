import os

os.environ.setdefault("DB_ADDR", "localhost")
os.environ.setdefault("DB_USER", "test")
os.environ.setdefault("DB_PASSWORD", "test")
os.environ.setdefault("DB_NAME", "test")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import user_backend.db.session as session_module
from user_backend.models.base import Base
from user_backend.models.user import User
from user_backend.__main__ import app

TEST_DB_URL = "sqlite:///./test.db"
test_engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

session_module.engine = test_engine
session_module._session = TestSessionLocal

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    with TestSessionLocal() as db:
        db.add(User(name="Ivan Ivanov", age=25, male=True))
        db.add(User(name="Petr Petrov", age=30, male=True))
        db.commit()
    yield
    Base.metadata.drop_all(bind=test_engine)

def test_get_existed_user():
    response = client.get("/api/v1/users/1")
    assert response.status_code == 200
    assert response.json() == {"id": 1, "name": "Ivan Ivanov", "age": 25, "male": True}

def test_get_unexisted_user():
    response = client.get("/api/v1/users/999")
    assert response.status_code == 404

def test_create_user():
    response = client.post("/api/v1/users/", json={"name": "Anna Smirnova", "age": 22, "male": False})
    assert response.status_code == 201
    user_id = response.json()
    assert user_id == 3
    get_resp = client.get(f"/api/v1/users/{user_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["name"] == "Anna Smirnova"

def test_update_user_name():
    response = client.put("/api/v1/users/1", json={"name": "Ivan Updated"})
    assert response.status_code == 204
    get_resp = client.get("/api/v1/users/1")
    assert get_resp.json()["name"] == "Ivan Updated"

def test_delete_user():
    response = client.delete("/api/v1/users", params={"user_id": 1})
    assert response.status_code == 204
    get_resp = client.get("/api/v1/users/1")
    assert get_resp.status_code == 404

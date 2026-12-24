import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import database
from app.main import app
from app.models import House
from app.routers import admin


@pytest.fixture
def test_database(tmp_path, monkeypatch):
    db_file = tmp_path / "test.db"
    engine = create_engine(f"sqlite:///{db_file}", connect_args={"check_same_thread": False})
    database.Base.metadata.create_all(bind=engine)
    monkeypatch.setattr(database, "DB_FILE", db_file)
    monkeypatch.setattr(database, "SessionLocal", sessionmaker(bind=engine))
    monkeypatch.setattr(admin, "ROOT", tmp_path)
    monkeypatch.setattr(admin, "ADMIN_PASSWORD", "test-password")
    yield db_file
    engine.dispose()


@pytest.fixture
def client(test_database):
    with TestClient(app, follow_redirects=False, base_url="https://testserver") as test_client:
        with database.SessionLocal() as db:
            db.add_all([
                House(title="Дом с просторной террасой", area=112, floors=1, rooms=3, location="Уфа",
                      image="/static/img/house-1.jpg",
                      gallery="/static/img/house-1-side.jpg\n/static/img/house-1-rear.jpg"),
                House(title="Семейный двухэтажный дом", area=158, floors=2, rooms=4, location="Уфа"),
                House(title="Компактный загородный дом", area=96, floors=1, rooms=2, location="Уфа"),
            ])
            db.commit()
        yield test_client


@pytest.fixture
def csrf(client):
    response = client.get("/")
    return re.search(r'name="csrf_token" value="([^"]+)"', response.text).group(1)


@pytest.fixture
def admin_client(client, csrf):
    response = client.post("/admin/login", data={"password": "test-password", "csrf_token": csrf})
    assert response.status_code == 303
    return client


@pytest.fixture
def house_data(csrf):
    return {
        "title": "Дом на Лесной",
        "location": "Уфа",
        "area": 140,
        "land_area": 800,
        "floors": 2,
        "rooms": 4,
        "walls": "Кирпич",
        "foundation": "Плита",
        "utilities": "Электричество",
        "address": "Уфимский район",
        "description": "Готовый дом",
        "published": "yes",
        "csrf_token": csrf,
    }


@pytest.fixture
def request_data(csrf):
    return {
        "name": "Анна-Мария",
        "phone": "89121232123",
        "agreement": "yes",
        "message": "Хочу посмотреть дом",
        "csrf_token": csrf,
    }

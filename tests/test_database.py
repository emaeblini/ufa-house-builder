import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import OperationalError

from app import database
from app.main import app
from app.models import Callback, House


def test_database_restart(test_database):
    with database.SessionLocal() as db:
        db.add(House(title="Мой дом", area=120, floors=1, rooms=3, location="Уфа",
                     latitude=54.73512345, longitude=55.95812345))
        db.add(Callback(name="Иван", phone="+7 (912) 123-21-23", manager_comment="Перезвонить"))
        db.commit()

    original = test_database.read_bytes()
    for _ in range(2):
        with TestClient(app) as client:
            assert "Мой дом" in client.get("/houses").text
            with database.SessionLocal() as db:
                house = db.query(House).one()
                assert house.latitude == 54.73512345
                assert house.longitude == 55.95812345
                assert db.query(Callback).one().manager_comment == "Перезвонить"
        assert test_database.read_bytes() == original


def test_missing_database(tmp_path, monkeypatch):
    missing = tmp_path / "missing.db"
    monkeypatch.setattr(database, "DB_FILE", missing)
    with pytest.raises(RuntimeError, match="Не найден файл site.db"):
        with TestClient(app):
            pass
    assert not missing.exists()


def test_database_connection_does_not_create_file(tmp_path):
    missing = tmp_path / "missing.db"
    engine = create_engine(database.engine.url.set(database=missing.as_uri()))
    try:
        with pytest.raises(OperationalError):
            with engine.connect():
                pass
        assert not missing.exists()
    finally:
        engine.dispose()

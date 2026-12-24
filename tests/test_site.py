import pytest

from app import core, database
from app.models import Callback, House


@pytest.mark.parametrize(("path", "text"), [
    ("/", "Частные дома"),
    ("/houses", "Дома в продаже"),
    ("/works", "Наши работы"),
    ("/about", "О компании"),
    ("/privacy", "Политика обработки ПДн"),
    ("/consent", "Согласие на обработку ПДн"),
    ("/thanks", "Спасибо за заявку!"),
    ("/admin/login", "Администратор"),
])
def test_main_pages(client, path, text):
    response = client.get(path)
    assert response.status_code == 200
    assert text in response.text


def test_contacts_redirect(client):
    response = client.get("/contacts")
    assert response.status_code == 307
    assert response.headers["location"] == "/about#contacts"


def test_catalog(client):
    response = client.get("/houses")
    assert "Дом с просторной террасой" in response.text
    assert "Семейный двухэтажный дом" in response.text
    assert "Компактный загородный дом" in response.text
    assert "условные примеры" not in response.text
    assert "Нет опубликованных работ" in client.get("/works").text


def test_catalog_filters(client):
    response = client.get("/houses?floors=2&min_area=100&max_area=170")
    assert response.status_code == 200
    assert "Семейный двухэтажный дом" in response.text
    assert "Компактный загородный дом" not in response.text
    assert "ничего не найдено" in client.get("/houses?min_area=1000").text
    assert client.get("/houses?floors=abc&min_area=xyz").status_code == 200


def test_house_page(client):
    response = client.get("/houses/1")
    assert response.status_code == 200
    assert "Дом с просторной террасой" in response.text
    assert "house-1-side.jpg" in response.text
    assert "house-1-rear.jpg" in response.text
    assert "Материал стен" in response.text
    assert "объект не подтверждён" not in response.text
    assert client.get("/houses/999").status_code == 404
    assert client.get("/works/999").status_code == 404


def test_hidden_house(client):
    with database.SessionLocal() as db:
        house = db.get(House, 1)
        title = house.title
        house.published = False
        db.commit()

    assert title not in client.get("/houses").text
    assert client.get("/houses/1").status_code == 404


@pytest.mark.parametrize("ajax", [False, True])
def test_create_request(client, request_data, ajax):
    headers = {"Accept": "application/json"} if ajax else {}
    response = client.post("/requests", data={**request_data, "house_id": "1"}, headers=headers)
    if ajax:
        assert response.status_code == 200
        assert response.json() == {"redirect": "/thanks"}
    else:
        assert response.status_code == 303
        assert response.headers["location"] == "/thanks"

    with database.SessionLocal() as db:
        callback = db.query(Callback).one()
        assert callback.name == "Анна-Мария"
        assert callback.phone == "+7 (912) 123-21-23"
        assert callback.message == "Хочу посмотреть дом"
        assert callback.house_title == "Дом с просторной террасой"
        assert callback.processed is False
        assert callback.consent_at is not None


@pytest.mark.parametrize(("field", "value", "error"), [
    ("name", "123", "name"),
    ("name", "Иван@", "name"),
    ("name", "", "name"),
    ("phone", "8912", "phone"),
    ("phone", "+8 (912) 123-21-23", "phone"),
    ("phone", "абв", "phone"),
    ("agreement", "", "agreement"),
    ("csrf_token", "неверный токен", "form"),
])
def test_invalid_request(client, request_data, field, value, error):
    response = client.post(
        "/requests", data={**request_data, field: value},
        headers={"Accept": "application/json"},
    )
    assert response.status_code == 422
    assert error in response.json()["errors"]
    with database.SessionLocal() as db:
        assert db.query(Callback).count() == 0


def test_invalid_request_html(client, request_data):
    response = client.post("/requests", data={**request_data, "phone": "123"})
    assert response.status_code == 422
    assert "Введите полный номер" in response.text
    assert 'id="phone-error"' in response.text
    assert 'value="123"' in response.text


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_docs_disabled(client, path):
    assert client.get(path).status_code == 404


@pytest.mark.parametrize("path", ["/privacy", "/consent"])
def test_document_placeholder(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert "Документ находится в разработке" in response.text
    assert "alert-note" not in response.text
    assert "Черновик документа" not in response.text


def test_static_contacts(client, monkeypatch):
    monkeypatch.setattr(core, "CONTACT_PHONE", "8 (987) 123-12-12")
    monkeypatch.setattr(core, "CONTACT_EMAIL", "ufa@example.org")
    page = client.get("/about").text
    assert page.count("8 (987) 123-12-12") == 2
    assert page.count("ufa@example.org") == 2
    assert 'href="tel:' not in page
    assert 'href="mailto:' not in page
    assert "Заказать звонок" in page and "Оставить заявку" in page

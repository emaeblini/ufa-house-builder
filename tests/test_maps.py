import json

import pytest
import requests

from app import core, database
from app.models import House


def test_map_keys_and_public_pages(client, monkeypatch):
    monkeypatch.setattr(core, "YANDEX_MAPS_KEY", "maps-test")
    monkeypatch.setattr(core, "YANDEX_SUGGEST_KEY", "suggest-test")
    monkeypatch.setattr(core, "YANDEX_GEOCODER_KEY", "server-secret-test")
    assert 'id="house-map"' not in client.get("/houses/1").text

    with database.SessionLocal() as db:
        house = db.get(House, 1)
        house.address = "Адрес дома в продаже"
        house.latitude = 54.735
        house.longitude = 55.958
        work = db.get(House, 2)
        work.section = "works"
        work.address = "Старый адрес портфолио"
        work.latitude = 54.7
        work.longitude = 55.9
        db.commit()

    page = client.get("/houses/1").text
    assert 'id="house-map"' in page
    assert 'data-latitude="54.735"' in page
    assert 'data-longitude="55.958"' in page
    assert "maps-test" in page
    assert "Адрес дома в продаже" in page
    assert "Адрес дома в продаже" in client.get("/houses").text
    assert "suggest-test" not in page
    assert "server-secret-test" not in page
    for path in ("/works", "/works/2"):
        portfolio_page = client.get(path).text
        assert 'id="house-map"' not in portfolio_page
        assert "maps.js" not in portfolio_page
        assert "<dt>Адрес</dt>" not in portfolio_page
        assert "Старый адрес портфолио" not in portfolio_page
    assert "maps.js" not in client.get("/houses").text

    monkeypatch.setattr(core, "YANDEX_MAPS_KEY", "")
    assert 'id="house-map"' not in client.get("/houses/1").text


def test_admin_map_form(admin_client, monkeypatch):
    monkeypatch.setattr(core, "YANDEX_MAPS_KEY", "maps-test")
    monkeypatch.setattr(core, "YANDEX_SUGGEST_KEY", "suggest-test")
    monkeypatch.setattr(core, "YANDEX_GEOCODER_KEY", "server-secret-test")
    for path in ("/admin/houses/new", "/admin/houses/1/edit"):
        page = admin_client.get(path).text
        assert 'id="admin-map"' in page
        assert 'name="address"' in page
        assert 'name="latitude"' in page and 'name="longitude"' in page
        assert 'data-suggest-key="suggest-test"' in page
        assert 'id="find-address"' in page
        assert "server-secret-test" not in page
    with database.SessionLocal() as db:
        work = db.get(House, 2)
        work.section = "works"
        work.address = "Старый адрес портфолио"
        work.latitude = 54.7
        work.longitude = 55.9
        db.commit()

    for path in ("/admin/works/new", "/admin/works/2/edit"):
        response = admin_client.get(path)
        assert response.status_code == 200
        page = response.text
        assert 'name="location"' in page
        assert 'name="address"' not in page
        assert 'name="latitude"' not in page
        assert 'name="longitude"' not in page
        assert 'id="admin-map"' not in page
        assert 'id="find-address"' not in page
        assert "maps.js" not in page
        assert "Старый адрес портфолио" not in page

    monkeypatch.setattr(core, "YANDEX_MAPS_KEY", "")
    page = admin_client.get("/admin/houses/new").text
    assert 'id="admin-map"' not in page
    assert 'name="latitude"' in page


def test_save_move_clear_coordinates(admin_client, house_data, monkeypatch):
    monkeypatch.setattr(core, "YANDEX_MAPS_KEY", "maps-test")
    data = {**house_data, "address": "Уфимский район, новый дом", "latitude": "54.7", "longitude": "55.9"}
    assert admin_client.post("/admin/houses/new", data=data).status_code == 303
    with database.SessionLocal() as db:
        house = db.query(House).filter_by(title=data["title"]).one()
        house_id = house.id
        assert (house.latitude, house.longitude) == (54.7, 55.9)
        assert house.address == data["address"]
    edit_url = f"/admin/houses/{house_id}/edit"
    assert 'value="54.7"' in admin_client.get(edit_url).text
    data["latitude"] = "54.712345"
    data["longitude"] = "55.987654"
    assert admin_client.post(edit_url, data=data).status_code == 303
    page = admin_client.get(f"/houses/{house_id}").text
    assert 'data-latitude="54.712345"' in page
    assert 'data-longitude="55.987654"' in page
    response = admin_client.post(edit_url, data={**data, "latitude": "", "longitude": ""})
    assert response.status_code == 303
    assert 'id="house-map"' not in admin_client.get(f"/houses/{house_id}").text
    with database.SessionLocal() as db:
        house = db.get(House, house_id)
        assert house.latitude is None and house.longitude is None


def test_edit_address_without_coordinates(admin_client, house_data):
    with database.SessionLocal() as db:
        house = db.get(House, 1)
        house.address = house_data["address"]
        house.latitude = 54.73512345
        house.longitude = 55.95812345
        db.commit()

    url = "/admin/houses/1/edit"
    assert admin_client.post(url, data=house_data).status_code == 303
    with database.SessionLocal() as db:
        house = db.get(House, 1)
        assert (house.latitude, house.longitude) == (54.73512345, 55.95812345)

    assert admin_client.post(url, data={**house_data, "address": "Другой адрес"}).status_code == 303
    with database.SessionLocal() as db:
        house = db.get(House, 1)
        assert house.latitude is None and house.longitude is None


@pytest.mark.parametrize(("latitude", "longitude"), [
    ("54.7", ""), ("", "55.9"), ("abc", "55.9"), ("91", "55.9"),
    ("54.7", "-181"), ("NaN", "55.9"), ("54.7", "inf"),
])
def test_bad_coordinates(admin_client, house_data, latitude, longitude):
    response = admin_client.post("/admin/houses/new", data={
        **house_data, "latitude": latitude, "longitude": longitude,
    })
    assert response.status_code == 400
    assert 'class="form-error"' in response.text
    with database.SessionLocal() as db:
        assert db.query(House).count() == 3


def test_geocoder_access(client, csrf):
    assert client.post("/admin/geocode", data={"address": "Уфа", "csrf_token": csrf}).status_code == 403


def test_geocoder_no_key_and_empty_address(admin_client, csrf, monkeypatch):
    monkeypatch.setattr(core, "YANDEX_GEOCODER_KEY", "")
    assert admin_client.post("/admin/geocode", data={"address": "Уфа"}).status_code == 403
    assert admin_client.post("/admin/geocode", data={"csrf_token": csrf}).status_code == 400
    assert admin_client.post("/admin/geocode", data={"address": "Уфа", "csrf_token": csrf}).status_code == 503


@pytest.mark.parametrize("kind", ["found", "empty", "error", "timeout"])
def test_geocoder(admin_client, csrf, monkeypatch, kind):
    monkeypatch.setattr(core, "YANDEX_GEOCODER_KEY", "test-key")

    def get(url, params, timeout):
        assert url == "https://geocode-maps.yandex.ru/v1"
        assert params["apikey"] == "test-key"
        assert params["geocode"] == "Уфимский район, Зубово"
        assert timeout == 5
        if kind == "timeout":
            raise requests.Timeout()
        response = requests.Response()
        response.status_code = 403 if kind == "error" else 200
        obj = {"GeoObject": {"Point": {"pos": "55.9 54.7"},
                              "metaDataProperty": {"GeocoderMetaData": {"precision": "exact"}}}}
        items = [] if kind == "empty" else [obj]
        response._content = json.dumps({"response": {"GeoObjectCollection": {"featureMember": items}}}).encode()
        return response

    monkeypatch.setattr(requests, "get", get)
    response = admin_client.post("/admin/geocode", data={"address": "Уфимский район, Зубово", "csrf_token": csrf})
    if kind == "found":
        assert response.status_code == 200
        assert response.json() == {"latitude": 54.7, "longitude": 55.9, "precision": "exact"}
    elif kind == "empty":
        assert response.status_code == 404
    else:
        assert response.status_code == 502


@pytest.mark.parametrize("extra_fields", [False, True])
def test_create_portfolio_without_address(admin_client, house_data, extra_fields):
    data = dict(house_data)
    data.pop("address")
    if extra_fields:
        data.update(address="а" * 201, latitude="не число", longitude="")
    response = admin_client.post("/admin/works/new", data=data)
    assert response.status_code == 303
    with database.SessionLocal() as db:
        house = db.query(House).filter_by(title=data["title"]).one()
        house_id = house.id
        assert house.section == "works"
        assert house.address == ""
        assert house.latitude is None and house.longitude is None


def test_edit_existing_portfolio(admin_client, house_data):
    with database.SessionLocal() as db:
        work = db.get(House, 1)
        work.section = "works"
        work.address = "Старый адрес портфолио"
        work.latitude = 54.7
        work.longitude = 55.9
        photos = work.photos
        sale = db.get(House, 2)
        sale.address = "Адрес дома в продаже"
        sale.latitude = 54.735
        sale.longitude = 55.958
        db.commit()

    data = {**house_data, "title": "Обновлённая работа", "address": "Новый адрес",
            "latitude": "1000", "longitude": "ошибка"}
    response = admin_client.post("/admin/works/1/edit", data=data)
    assert response.status_code == 303

    with database.SessionLocal() as db:
        work = db.get(House, 1)
        assert work.title == data["title"]
        assert work.area == data["area"]
        assert work.description == data["description"]
        assert work.photos == photos
        assert work.address == "Старый адрес портфолио"
        assert (work.latitude, work.longitude) == (54.7, 55.9)
        sale = db.get(House, 2)
        assert sale.address == "Адрес дома в продаже"
        assert (sale.latitude, sale.longitude) == (54.735, 55.958)

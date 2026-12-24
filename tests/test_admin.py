from pathlib import Path

import pytest

from app import database
from app.models import Callback, House


def test_login_logout(client, csrf):
    wrong = client.post("/admin/login", data={"password": "wrong", "csrf_token": csrf})
    assert "Неверный пароль" in wrong.text
    assert client.get("/admin").status_code == 403

    response = client.post("/admin/login", data={"password": "test-password", "csrf_token": csrf})
    assert response.status_code == 303
    assert response.headers["location"] == "/admin"
    assert client.get("/admin").status_code == 200

    response = client.post("/admin/logout", data={"csrf_token": csrf})
    assert response.status_code == 303
    assert client.get("/admin").status_code == 403


@pytest.mark.parametrize(("method", "path"), [
    ("GET", "/admin"),
    ("GET", "/admin/houses/new"),
    ("GET", "/admin/works/1/edit"),
    ("POST", "/admin/houses/new"),
    ("POST", "/admin/houses/1/edit"),
    ("POST", "/admin/works/1/delete"),
    ("POST", "/admin/requests/1/update"),
    ("POST", "/admin/logout"),
])
def test_admin_access(client, method, path):
    assert client.request(method, path).status_code == 403


def test_admin_csrf(client):
    response = client.post("/admin/login", data={"password": "test-password"})
    assert response.status_code == 403


def test_close_request(admin_client, request_data, csrf):
    for _ in range(2):
        response = admin_client.post("/requests", data=request_data)
        assert response.status_code == 303
    page = admin_client.get("/admin")
    assert "Вы действительно хотите закрыть заявку?" in page.text

    data = {"action": "close", "csrf_token": csrf}
    headers = {"Accept": "application/json"}
    response = admin_client.post("/admin/requests/1/update", data=data, headers=headers)
    assert response.status_code == 200
    assert response.json() == {"processed": True, "new_count": 1}

    assert admin_client.post("/admin/requests/1/update", data=data, headers=headers).json()["new_count"] == 1
    with database.SessionLocal() as db:
        assert db.get(Callback, 1).processed is True
        assert db.get(Callback, 2).processed is False
    assert "Закрыта" in admin_client.get("/admin").text


def test_manager_comment(admin_client, request_data, csrf):
    admin_client.post("/requests", data=request_data)
    for comment in ("Не отвечает", "Перезвонить завтра"):
        response = admin_client.post("/admin/requests/1/update", data={
            "csrf_token": csrf, "action": "save", "manager_comment": comment,
        })
        assert response.status_code == 303
        with database.SessionLocal() as db:
            callback = db.get(Callback, 1)
            assert callback.manager_comment == comment
            assert callback.processed is False
        page = admin_client.get("/admin").text
        assert f'<span class="comment-text">{comment}</span>' in page
        assert 'button type="button" class="comment-pencil"' in page
        assert '<summary' not in page
        assert 'data-cancel-comment' in page
    assert "+7 (912) 123-21-23" in admin_client.get("/admin").text


def test_request_update_errors(admin_client, request_data, csrf):
    admin_client.post("/requests", data=request_data)
    assert admin_client.post("/admin/requests/1/update", data={"action": "close"}).status_code == 403
    assert admin_client.post("/admin/requests/999/update", data={"action": "close", "csrf_token": csrf}).status_code == 404
    assert admin_client.post("/admin/requests/1/update", data={"action": "unknown", "csrf_token": csrf}).status_code == 400
    with database.SessionLocal() as db:
        assert db.get(Callback, 1).processed is False


def test_house_add_edit_delete(admin_client, house_data, csrf):
    assert admin_client.get("/admin/houses/new").status_code == 200
    response = admin_client.post("/admin/houses/new", data=house_data)
    assert response.status_code == 303
    with database.SessionLocal() as db:
        house = db.query(House).filter_by(title=house_data["title"]).one()
        house_id = house.id
        assert house.section == "houses"
        assert house.area == 140
        assert house.land_area == 800
        assert house.floors == 2
        assert house.rooms == 4
        assert house.location == "Уфа"
        assert house.walls == "Кирпич"
        assert house.foundation == "Плита"
        assert house.utilities == "Электричество"
        assert house.address == "Уфимский район"
        assert house.description == "Готовый дом"
        assert house.published is True

    assert house_data["title"] in admin_client.get(f"/houses/{house_id}").text
    assert admin_client.get(f"/admin/houses/{house_id}/edit").status_code == 200

    response = admin_client.post(f"/admin/houses/{house_id}/edit", data={
        **house_data, "title": "Новая улица", "area": 160, "walls": "Газобетон", "published": "",
    })
    assert response.status_code == 303
    with database.SessionLocal() as db:
        house = db.get(House, house_id)
        assert house.title == "Новая улица"
        assert house.area == 160
        assert house.walls == "Газобетон"
        assert house.published is False

    response = admin_client.post(f"/admin/houses/{house_id}/delete", data={"csrf_token": csrf})
    assert response.status_code == 303
    assert admin_client.get(f"/houses/{house_id}").status_code == 404
    with database.SessionLocal() as db:
        assert db.get(House, house_id) is None


def test_separate_sections(admin_client, house_data, csrf):
    assert admin_client.get("/admin/works/new").status_code == 200
    assert admin_client.post("/admin/works/new", data={**house_data, "title": "Построенный дом"}).status_code == 303
    assert admin_client.post("/admin/houses/new", data={**house_data, "title": "Дом для продажи"}).status_code == 303

    with database.SessionLocal() as db:
        work_id = db.query(House).filter_by(title="Построенный дом").one().id
        sale_id = db.query(House).filter_by(title="Дом для продажи").one().id
    catalog = admin_client.get("/houses").text
    works = admin_client.get("/works").text
    assert "Дом для продажи" in catalog and "Построенный дом" not in catalog
    assert "Построенный дом" in works and "Дом для продажи" not in works
    assert admin_client.get(f"/works/{work_id}").status_code == 200
    assert admin_client.get(f"/houses/{work_id}").status_code == 404
    assert admin_client.get(f"/works/{sale_id}").status_code == 404
    assert admin_client.get(f"/admin/houses/{work_id}/edit").status_code == 404
    assert admin_client.post(f"/admin/houses/{work_id}/delete", data={"csrf_token": csrf}).status_code == 404

    response = admin_client.post(f"/admin/works/{work_id}/edit", data={**house_data, "title": "Работа 2"})
    assert response.status_code == 303
    assert "Работа 2" in admin_client.get("/works").text
    assert admin_client.post(f"/admin/works/{work_id}/delete", data={"csrf_token": csrf}).status_code == 303
    assert admin_client.get(f"/works/{work_id}").status_code == 404
    assert admin_client.get(f"/houses/{sale_id}").status_code == 200
    assert admin_client.get("/admin/unknown/new").status_code == 404


@pytest.mark.parametrize(("field", "value"), [
    ("title", ""),
    ("area", 0),
    ("land_area", -5),
    ("floors", 5),
    ("rooms", "abc"),
    ("title", "x" * 151),
])
def test_invalid_house(admin_client, house_data, field, value):
    response = admin_client.post("/admin/houses/new", data={**house_data, field: value})
    assert response.status_code == 400
    assert 'class="form-error"' in response.text
    if field != "floors":
        assert '<option value="2" selected>' in response.text
    with database.SessionLocal() as db:
        assert db.query(House).count() == 3


@pytest.mark.parametrize("section", ["houses", "works"])
def test_photo_upload(admin_client, house_data, tmp_path, section):
    page = admin_client.get(f"/admin/{section}/new")
    assert page.status_code == 200
    assert 'name="image"' not in page.text
    assert 'multiple' in page.text

    image = (Path(__file__).resolve().parents[1] / "static" / "img" / "house-1.jpg").read_bytes()
    response = admin_client.post(f"/admin/{section}/new",
                                 data={**house_data, "image": "https://example.org/photo.jpg"}, files=[
        ("photos", ("front.jpg", image, "image/jpeg")),
        ("photos", ("back.jpg", image, "image/jpeg")),
    ])
    assert response.status_code == 303
    with database.SessionLocal() as db:
        house = db.query(House).filter_by(title=house_data["title"]).one()
        house_id, photos = house.id, house.photos
    assert len(photos) == 2
    for photo in photos:
        assert (tmp_path / photo.lstrip("/")).read_bytes() == image

    page = admin_client.get(f"/admin/{section}/{house_id}/edit")
    assert page.status_code == 200
    assert 'name="image"' not in page.text
    assert 'name="remove_photo"' in page.text
    assert photos[0] in page.text and photos[1] in page.text

    response = admin_client.post(f"/admin/{section}/{house_id}/edit", data={
        **house_data, "remove_photo": photos[0], "image": "/static/img/house-3.jpg",
    }, files={"photos": ("side.jpg", image, "image/jpeg")})
    assert response.status_code == 303
    with database.SessionLocal() as db:
        updated = db.get(House, house_id).photos
        assert len(updated) == 2
        assert updated[0] == photos[1]
        assert updated[1] not in photos
        assert updated[1].startswith("/static/uploads/")
        assert (tmp_path / updated[1].lstrip("/")).read_bytes() == image


def test_invalid_photo(admin_client, house_data):
    response = admin_client.post("/admin/houses/new", data=house_data, files={
        "photos": ("bad.txt", b"not an image", "text/plain"),
    })
    assert response.status_code == 400
    assert "JPG, PNG или WebP" in response.text
    with database.SessionLocal() as db:
        assert db.query(House).count() == 3


def test_manager_comment_ajax(admin_client, request_data, csrf):
    admin_client.post("/requests", data=request_data)
    headers = {"Accept": "application/json"}
    for comment in ("  Перезвонить завтра  ", "", "<b>Текст</b>"):
        response = admin_client.post("/admin/requests/1/update", data={
            "csrf_token": csrf, "action": "save", "manager_comment": comment,
        }, headers=headers)
        assert response.status_code == 200
        assert response.json() == {"manager_comment": comment.strip()}
        with database.SessionLocal() as db:
            callback = db.get(Callback, 1)
            assert callback.manager_comment == comment.strip()
            assert not callback.processed


@pytest.mark.parametrize("limit", ["count", "size"])
def test_photo_limits(admin_client, house_data, limit):
    image = (Path(__file__).resolve().parents[1] / "static" / "img" / "house-1.jpg").read_bytes()
    if limit == "count":
        files = [("photos", (f"{i}.jpg", image, "image/jpeg")) for i in range(13)]
        error = "не более 12 фотографий"
    else:
        large = image.ljust(8 * 1024 * 1024 + 1, b"\0")
        files = {"photos": ("large.jpg", large, "image/jpeg")}
        error = "не должен превышать 8 МБ"
    response = admin_client.post("/admin/houses/new", data=house_data, files=files)
    assert response.status_code == 400
    assert error in response.text
    with database.SessionLocal() as db:
        assert db.query(House).count() == 3


@pytest.mark.parametrize("section", ["houses", "works"])
def test_delete_house_ajax(admin_client, csrf, section):
    with database.SessionLocal() as db:
        db.get(House, 1).section = section
        db.get(House, 2).section = section
        db.commit()

    page = admin_client.get("/admin").text
    assert 'id="confirm-dialog"' in page
    assert 'class="delete-house"' in page
    assert "return confirm(" not in page

    url = f"/admin/{section}/1/delete"
    headers = {"Accept": "application/json"}
    assert admin_client.post(url, headers=headers).status_code == 403
    wrong_section = "works" if section == "houses" else "houses"
    assert admin_client.post(f"/admin/{wrong_section}/1/delete",
                             data={"csrf_token": csrf}, headers=headers).status_code == 404

    response = admin_client.post(url, data={"csrf_token": csrf}, headers=headers)
    assert response.status_code == 200
    assert response.json() == {"deleted": True, "house_count": 2}
    with database.SessionLocal() as db:
        assert db.get(House, 1) is None
        assert db.get(House, 2) is not None
        assert db.get(House, 3) is not None


def test_delete_request_requires_admin(client, request_data, csrf):
    assert client.post("/requests", data=request_data).status_code == 303
    response = client.post("/admin/requests/1/update",
                           data={"action": "delete", "csrf_token": csrf},
                           headers={"Accept": "application/json"})
    assert response.status_code == 403
    with database.SessionLocal() as db:
        assert db.get(Callback, 1) is not None


@pytest.mark.parametrize("processed", [False, True])
def test_delete_request(admin_client, request_data, csrf, processed):
    for _ in range(2):
        assert admin_client.post("/requests", data=request_data).status_code == 303
    with database.SessionLocal() as db:
        db.get(Callback, 1).processed = processed
        db.commit()

    page = admin_client.get("/admin").text
    assert page.count('class="delete-request"') == 2
    assert page.count('aria-label="Удалить заявку"') == 2

    url = "/admin/requests/1/update"
    headers = {"Accept": "application/json"}
    assert admin_client.post(url, data={"action": "delete"}, headers=headers).status_code == 403
    data = {"action": "delete", "csrf_token": csrf}
    assert admin_client.post("/admin/requests/999/update", data=data, headers=headers).status_code == 404

    response = admin_client.post(url, data=data, headers=headers)
    assert response.status_code == 200
    assert response.json() == {"deleted": True, "request_count": 1, "new_count": 1}
    with database.SessionLocal() as db:
        assert db.get(Callback, 1) is None
        assert db.get(Callback, 2) is not None
        assert db.query(House).count() == 3

    assert admin_client.post("/admin/requests/2/update", data=data).status_code == 303
    page = admin_client.get("/admin").text
    assert 'class="delete-request"' not in page
    assert "Заявок пока нет" in page

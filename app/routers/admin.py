import secrets
from uuid import uuid4

import requests
from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.orm import Session
from starlette.datastructures import UploadFile

from .. import core
from ..core import ADMIN_PASSWORD, ROOT, check_csrf, render
from ..database import get_db
from ..models import Callback, House
from ..validation import parse_coordinates


router = APIRouter(prefix="/admin")


def check_admin(request: Request):
    if not request.session.get("admin"):
        raise HTTPException(status_code=403, detail="Доступ только для администратора")


@router.get("/login")
def login_page(request: Request):
    return render(request, "admin/login.html", active="")


@router.post("/login")
def login(request: Request, password: str = Form(...), csrf_token: str = Form("")):
    check_csrf(request, csrf_token)
    if not ADMIN_PASSWORD or not secrets.compare_digest(password.encode(), ADMIN_PASSWORD.encode()):
        return render(request, "admin/login.html", error="Неверный пароль или пароль не настроен")
    request.session["admin"] = True
    return RedirectResponse("/admin", status_code=303)


@router.post("/logout")
def logout(request: Request, csrf_token: str = Form("")):
    check_admin(request)
    check_csrf(request, csrf_token)
    request.session.clear()
    return RedirectResponse("/", status_code=303)


@router.get("")
def dashboard(request: Request, db: Session = Depends(get_db)):
    check_admin(request)
    houses = db.query(House).filter_by(section="houses").order_by(House.id.desc()).all()
    works = db.query(House).filter_by(section="works").order_by(House.id.desc()).all()
    callbacks = db.query(Callback).order_by(Callback.id.desc()).all()
    new_count = sum(not callback.processed for callback in callbacks)
    return render(request, "admin/dashboard.html", houses=houses, works=works, callbacks=callbacks,
                  new_count=new_count, active="")


def section_title(section):
    if section == "houses":
        return "Дома в продаже"
    if section == "works":
        return "Портфолио"
    raise HTTPException(status_code=404)


def get_house(db, section, house_id):
    house = db.get(House, house_id)
    if house is None or house.section != section:
        raise HTTPException(status_code=404)
    return house


def house_form(request, section, house=None, error="", values=None):
    if values is None:
        values = house or {}
    return render(request, "admin/house_form.html", house=house, section=section,
                  section_name=section_title(section), values=values,
                  error=error, active="", status_code=400 if error else 200)


@router.post("/geocode")
def geocode(request: Request, address: str = Form(""), csrf_token: str = Form("")):
    check_admin(request)
    check_csrf(request, csrf_token)
    address = address.strip()
    if not address or len(address) > 200:
        raise HTTPException(status_code=400, detail="Введите адрес длиной до 200 символов.")
    if not core.YANDEX_GEOCODER_KEY:
        raise HTTPException(status_code=503, detail="Геокодер не настроен.")

    params = {
        "apikey": core.YANDEX_GEOCODER_KEY,
        "geocode": address,
        "lang": "ru_RU",
        "format": "json",
        "results": 1,
        "bbox": "55.25,54.35~56.7,55.2",
    }
    try:
        response = requests.get("https://geocode-maps.yandex.ru/v1", params=params, timeout=5)
        response.raise_for_status()
        objects = response.json()["response"]["GeoObjectCollection"]["featureMember"]
        if not objects:
            raise HTTPException(status_code=404, detail="Адрес не найден. Укажите точку на карте.")
        obj = objects[0]["GeoObject"]
        longitude, latitude = obj["Point"]["pos"].split()
        latitude, longitude = parse_coordinates(latitude, longitude)
        precision = obj["metaDataProperty"]["GeocoderMetaData"].get("precision", "")
    except (requests.RequestException, ValueError, KeyError, TypeError, IndexError, AttributeError):
        raise HTTPException(status_code=502, detail="Геокодер недоступен. Укажите точку на карте.")
    return {"latitude": latitude, "longitude": longitude, "precision": precision}


@router.get("/{section}/new")
def new_house_page(request: Request, section: str):
    check_admin(request)
    return house_form(request, section)


@router.post("/{section}/new")
async def new_house(request: Request, section: str, db: Session = Depends(get_db)):
    check_admin(request)
    section_title(section)
    return await save_house(request, section, db)


@router.get("/{section}/{house_id}/edit")
def edit_house_page(request: Request, section: str, house_id: int, db: Session = Depends(get_db)):
    check_admin(request)
    return house_form(request, section, get_house(db, section, house_id))


@router.post("/{section}/{house_id}/edit")
async def edit_house(request: Request, section: str, house_id: int, db: Session = Depends(get_db)):
    check_admin(request)
    section_title(section)
    return await save_house(request, section, db, get_house(db, section, house_id))


@router.post("/{section}/{house_id}/delete")
def delete_house(request: Request, section: str, house_id: int, csrf_token: str = Form(""),
                 db: Session = Depends(get_db)):
    check_admin(request)
    check_csrf(request, csrf_token)
    section_title(section)
    house = get_house(db, section, house_id)
    db.delete(house)
    db.commit()
    if "application/json" in request.headers.get("accept", ""):
        return JSONResponse({"deleted": True, "house_count": db.query(House).count()})
    return RedirectResponse("/admin#" + section, status_code=303)


def validate_house(values):
    try:
        for field in ("area", "land_area", "floors", "rooms"):
            values[field] = int(values[field] or 0)
    except ValueError:
        raise ValueError("Введите числовые характеристики дома.")

    limits = {"title": 150, "location": 150, "walls": 150, "foundation": 150,
              "utilities": 300, "description": 5000}
    if "address" in values:
        limits["address"] = 200
    for field, limit in limits.items():
        if len(values[field]) > limit:
            raise ValueError("Одно из текстовых полей слишком длинное.")
    if not values["title"] or not values["location"]:
        raise ValueError("Укажите название и расположение дома.")
    if not (1 <= values["area"] <= 2000 and 0 <= values["land_area"] <= 100000):
        raise ValueError("Проверьте площадь дома и участка.")
    if values["floors"] not in (1, 2, 3) or not 1 <= values["rooms"] <= 20:
        raise ValueError("Проверьте этажность и количество комнат.")


async def save_photos(form, house):
    removed = form.getlist("remove_photo")
    photos = []
    if house is not None:
        photos = [photo for photo in house.photos if photo not in removed]

    uploads = []
    for file in form.getlist("photos"):
        if isinstance(file, UploadFile) and file.filename:
            uploads.append(file)
    if len(photos) + len(uploads) > 12:
        raise ValueError("Можно добавить не более 12 фотографий.")
    new_photos = []
    max_size = 8 * 1024 * 1024
    for file in uploads:
        data = await file.read(max_size + 1)
        if len(data) > max_size:
            raise ValueError("Размер одного фото не должен превышать 8 МБ.")
        if data.startswith(b"\xff\xd8\xff"):
            extension = ".jpg"
        elif data.startswith(b"\x89PNG\r\n\x1a\n"):
            extension = ".png"
        elif data[:4] == b"RIFF" and data[8:12] == b"WEBP":
            extension = ".webp"
        else:
            raise ValueError("Загрузите фотографии в формате JPG, PNG или WebP.")
        new_photos.append((uuid4().hex + extension, data))

    if not new_photos:
        return photos
    upload_dir = ROOT / "static" / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    for filename, data in new_photos:
        (upload_dir / filename).write_bytes(data)
        photos.append("/static/uploads/" + filename)
    return photos


async def save_house(request, section, db, house=None):
    async with request.form() as form:
        check_csrf(request, form.get("csrf_token", ""))
        fields = ("title", "location", "description", "walls", "foundation", "utilities",
                  "area", "land_area", "floors", "rooms")
        if section == "houses":
            fields += ("address",)
        values = {}
        for field in fields:
            values[field] = str(form.get(field, "")).strip()
        values["published"] = form.get("published") == "yes"
        if section == "houses":
            if house is not None and "latitude" not in form and "longitude" not in form and values["address"] == house.address:
                values["latitude"] = house.latitude
                values["longitude"] = house.longitude
            else:
                values["latitude"] = str(form.get("latitude", "")).strip()
                values["longitude"] = str(form.get("longitude", "")).strip()
        try:
            validate_house(values)
            if section == "houses":
                values["latitude"], values["longitude"] = parse_coordinates(values["latitude"], values["longitude"])
            photos = await save_photos(form, house)
        except ValueError as error:
            return house_form(request, section, house, str(error), values)

    if house is None:
        house = House(section=section)
        db.add(house)
    house.title = values["title"]
    house.location = values["location"]
    house.description = values["description"]
    house.area = values["area"]
    house.land_area = values["land_area"]
    house.floors = values["floors"]
    house.rooms = values["rooms"]
    house.walls = values["walls"]
    house.foundation = values["foundation"]
    house.utilities = values["utilities"]
    if section == "houses":
        house.address = values["address"]
        house.latitude = values["latitude"]
        house.longitude = values["longitude"]
    house.published = values["published"]
    house.image = photos[0] if photos else ""
    house.gallery = "\n".join(photos[1:])
    db.commit()
    return RedirectResponse("/admin#" + section, status_code=303)


@router.post("/requests/{request_id}/update")
def update_request(request: Request, request_id: int, manager_comment: str = Form(""),
                   action: str = Form("save"), csrf_token: str = Form(""), db: Session = Depends(get_db)):
    check_admin(request)
    check_csrf(request, csrf_token)
    callback = db.get(Callback, request_id)
    if callback is None:
        raise HTTPException(status_code=404)
    if action == "save":
        callback.manager_comment = manager_comment.strip()[:1000]
    elif action == "close":
        callback.processed = True
    elif action == "delete":
        db.delete(callback)
    else:
        raise HTTPException(status_code=400, detail="Неизвестное действие")
    db.commit()
    if "application/json" in request.headers.get("accept", ""):
        if action == "save":
            return JSONResponse({"manager_comment": callback.manager_comment})
        new_count = db.query(Callback).filter_by(processed=False).count()
        if action == "delete":
            return JSONResponse({"deleted": True, "request_count": db.query(Callback).count(), "new_count": new_count})
        return JSONResponse({"processed": callback.processed, "new_count": new_count})
    return RedirectResponse("/admin#requests", status_code=303)

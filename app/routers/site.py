from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.orm import Session

from ..core import check_csrf, render
from ..database import get_db
from ..models import Callback, House
from ..validation import format_phone, valid_name


router = APIRouter()


def latest_houses(db):
    return db.query(House).filter_by(published=True, section="houses").order_by(House.id.desc()).limit(3).all()


@router.get("/")
def home(request: Request, db: Session = Depends(get_db)):
    houses = latest_houses(db)
    return render(request, "home.html", houses=houses, active="home")


@router.get("/houses")
def catalog(request: Request, floors: str = "", min_area: str = "", max_area: str = "",
            db: Session = Depends(get_db)):
    floor_count = None
    area_from = None
    area_to = None
    if floors.isdecimal() and len(floors) <= 1:
        floor_count = int(floors)
    if min_area.isdecimal() and len(min_area) <= 6:
        area_from = int(min_area)
    if max_area.isdecimal() and len(max_area) <= 6:
        area_to = int(max_area)

    query = db.query(House).filter_by(published=True, section="houses")
    if floor_count in (1, 2, 3):
        query = query.filter(House.floors == floor_count)
    if area_from:
        query = query.filter(House.area >= area_from)
    if area_to:
        query = query.filter(House.area <= area_to)
    houses = query.order_by(House.id.desc()).all()
    return render(
        request, "catalog.html", houses=houses, active="catalog",
        floors=floor_count, min_area=area_from, max_area=area_to,
    )


def house_page(request, db, house_id, section):
    house = db.query(House).filter_by(id=house_id, published=True, section=section).first()
    if house is None:
        raise HTTPException(status_code=404, detail="Дом не найден")
    active = "catalog" if section == "houses" else "works"
    return render(request, "house.html", house=house, active=active)


@router.get("/houses/{house_id}")
def house_detail(request: Request, house_id: int, db: Session = Depends(get_db)):
    return house_page(request, db, house_id, "houses")


@router.get("/works")
def works(request: Request, db: Session = Depends(get_db)):
    houses = db.query(House).filter_by(published=True, section="works").order_by(House.id.desc()).all()
    return render(request, "works.html", houses=houses, active="works")


@router.get("/works/{house_id}")
def work_detail(request: Request, house_id: int, db: Session = Depends(get_db)):
    return house_page(request, db, house_id, "works")


@router.get("/about")
def about(request: Request):
    return render(request, "about.html", active="about")


@router.get("/contacts")
def contacts():
    return RedirectResponse("/about#contacts", status_code=307)


@router.get("/privacy")
def privacy(request: Request):
    return render(request, "privacy.html", active="")


@router.get("/consent")
def consent(request: Request):
    return render(request, "consent.html", active="")


@router.get("/thanks")
def thanks(request: Request):
    return render(request, "thanks.html", active="")


@router.post("/requests")
def create_request(request: Request, name: str = Form(""), phone: str = Form(""),
                   agreement: str = Form(""), csrf_token: str = Form(""),
                   house_id: str = Form(""), message: str = Form(""), db: Session = Depends(get_db)):
    errors = {}
    name = name.strip(" ")
    formatted_phone = format_phone(phone.strip())
    if not valid_name(name):
        errors["name"] = "Введите имя: не менее двух букв, допустимы пробелы и дефисы."
    if not formatted_phone:
        errors["phone"] = "Введите полный номер в формате +7 (912) 123-45-67."
    if agreement != "yes":
        errors["agreement"] = "Подтвердите согласие на обработку данных."
    try:
        check_csrf(request, csrf_token)
    except HTTPException:
        errors["form"] = "Срок действия формы истёк. Обновите страницу и попробуйте снова."

    wants_json = "application/json" in request.headers.get("accept", "")
    if errors:
        if wants_json:
            return JSONResponse({"errors": errors}, status_code=422)
        houses = latest_houses(db)
        return render(request, "home.html", status_code=422, houses=houses, active="home",
                      callback_errors=errors, callback_open=True,
                      callback_values=dict(name=name, phone=phone, agreement=agreement,
                                           house_id=house_id, message=message))

    house_title = ""
    if house_id.isdecimal() and len(house_id) <= 10:
        house = db.get(House, int(house_id))
        if house is not None and house.published:
            house_title = house.title

    callback = Callback(name=name, phone=formatted_phone, message=message.strip()[:1000], house_title=house_title)
    db.add(callback)
    db.commit()
    if wants_json:
        return JSONResponse({"redirect": "/thanks"})
    return RedirectResponse("/thanks", status_code=303)

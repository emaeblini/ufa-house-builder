import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from fastapi import HTTPException, Request
from fastapi.templating import Jinja2Templates

from .validation import display_phone


ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

SITE_NAME = os.getenv("SITE_NAME", "Частные дома | Уфа")
CONTACT_PHONE = os.getenv("CONTACT_PHONE") or "8 987 123 45 67"
CONTACT_EMAIL = os.getenv("CONTACT_EMAIL", "")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
SESSION_SECRET = os.getenv("SESSION_SECRET") or secrets.token_hex(32)
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "0") == "1"
YANDEX_MAPS_KEY = os.getenv("YANDEX_MAPS_KEY", "").strip()
YANDEX_SUGGEST_KEY = os.getenv("YANDEX_SUGGEST_KEY", "").strip()
YANDEX_GEOCODER_KEY = os.getenv("YANDEX_GEOCODER_KEY", "").strip()

templates = Jinja2Templates(directory=str(ROOT / "templates"))
templates.env.filters["phone"] = display_phone


def render(request: Request, page: str, status_code: int = 200, **context):
    if "csrf" not in request.session:
        request.session["csrf"] = secrets.token_urlsafe(24)
    return templates.TemplateResponse(
        request,
        page,
        {
            "site_name": SITE_NAME,
            "contact_phone": CONTACT_PHONE,
            "contact_email": CONTACT_EMAIL,
            "yandex_maps_key": YANDEX_MAPS_KEY,
            "yandex_suggest_key": YANDEX_SUGGEST_KEY,
            "yandex_geocoder_enabled": bool(YANDEX_GEOCODER_KEY),
            "csrf_token": request.session["csrf"],
            **context,
        },
        status_code=status_code,
    )


def check_csrf(request: Request, token: str):
    saved = request.session.get("csrf", "")
    if not saved or not isinstance(token, str) or not secrets.compare_digest(saved.encode(), token.encode()):
        raise HTTPException(status_code=403, detail="Неверный токен формы")

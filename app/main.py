from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from .core import COOKIE_SECURE, ROOT, SESSION_SECRET
from . import database
from .routers import admin, site


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if not database.DB_FILE.is_file():
        raise RuntimeError("Не найден файл site.db.")
    yield


app = FastAPI(title="Сайт застройщика", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
    same_site="lax",
    https_only=COOKIE_SECURE,
)
app.mount("/static", StaticFiles(directory=str(ROOT / "static")), name="static")
app.include_router(site.router)
app.include_router(admin.router)

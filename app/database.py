from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


ROOT = Path(__file__).resolve().parent.parent
DB_FILE = ROOT / "site.db"
engine = create_engine(f"sqlite:///{DB_FILE.as_uri()}?mode=rw&uri=true", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    with SessionLocal() as db:
        yield db

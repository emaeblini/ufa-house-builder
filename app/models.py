from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class House(Base):
    __tablename__ = "houses"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(150))
    area: Mapped[int] = mapped_column(Integer)
    floors: Mapped[int] = mapped_column(Integer)
    rooms: Mapped[int] = mapped_column(Integer)
    location: Mapped[str] = mapped_column(String(150))
    description: Mapped[str] = mapped_column(Text, default="")
    image: Mapped[str] = mapped_column(String(500), default="")
    published: Mapped[bool] = mapped_column(Boolean, default=True)
    section: Mapped[str] = mapped_column(String(10), default="houses", server_default="houses")
    land_area: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    walls: Mapped[str] = mapped_column(String(150), default="", server_default="")
    foundation: Mapped[str] = mapped_column(String(150), default="", server_default="")
    utilities: Mapped[str] = mapped_column(String(300), default="", server_default="")
    address: Mapped[str] = mapped_column(String(200), default="", server_default="")
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    gallery: Mapped[str] = mapped_column(Text, default="", server_default="")

    @property
    def photos(self):
        photos = [self.image] + (self.gallery or "").splitlines()
        return [photo for photo in photos if photo]


class Callback(Base):
    __tablename__ = "callbacks"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    phone: Mapped[str] = mapped_column(String(30))
    message: Mapped[str] = mapped_column(Text, default="")
    house_title: Mapped[str] = mapped_column(String(150), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    consent_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    manager_comment: Mapped[str] = mapped_column(Text, default="", server_default="")
    processed: Mapped[bool] = mapped_column(Boolean, default=False)

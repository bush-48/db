from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class RecordCreate(BaseModel):
    @field_validator("*", mode="before")
    @classmethod
    def strip_strings(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value


class GuideCreate(RecordCreate):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=5, max_length=30)
    email: str = Field(min_length=3, max_length=120, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    experience_years: int = Field(ge=0, le=80)


class ClientCreate(RecordCreate):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=5, max_length=30)
    email: str = Field(min_length=3, max_length=120, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class TourCreate(RecordCreate):
    guide_id: int = Field(gt=0)
    name: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=2, max_length=2000)
    meeting_point: str = Field(min_length=2, max_length=200)
    duration_minutes: int = Field(gt=0)
    price: float = Field(ge=0)
    max_participants: int = Field(gt=0)


class BookingCreate(RecordCreate):
    tour_id: int = Field(gt=0)
    client_id: int = Field(gt=0)
    booking_date: date
    participants_count: int = Field(gt=0)
    status: Literal["new", "confirmed", "cancelled", "completed"]

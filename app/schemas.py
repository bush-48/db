from __future__ import annotations

import math
import re
from datetime import date
from typing import Any


class ValidationError(ValueError):
    pass


class RecordCreate:
    def __init__(self, values: dict[str, Any]) -> None:
        self.values = values

    @classmethod
    def validate(cls, data: Any) -> RecordCreate:
        raise NotImplementedError

    def to_dict(self) -> dict[str, Any]:
        return dict(self.values)


def _object(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise ValidationError("Ожидается объект с полями записи")
    return {
        key: value.strip() if isinstance(value, str) else value
        for key, value in data.items()
    }


def _string(
    value: Any,
    field: str,
    *,
    min_length: int = 1,
    max_length: int | None = None,
) -> str:
    if not isinstance(value, str):
        raise ValidationError(f"{field}: ожидается строка")
    value = value.strip()
    if len(value) < min_length:
        raise ValidationError(f"{field}: минимальная длина {min_length}")
    if max_length is not None and len(value) > max_length:
        raise ValidationError(f"{field}: максимальная длина {max_length}")
    return value


def _email(value: Any) -> str:
    value = _string(value, "email", min_length=3, max_length=120)
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
        raise ValidationError("email: некорректный адрес")
    return value


def _integer(
    value: Any,
    field: str,
    *,
    minimum: int | None = None,
    maximum: int | None = None,
) -> int:
    if isinstance(value, bool):
        raise ValidationError(f"{field}: ожидается целое число")
    if isinstance(value, int):
        result = value
    elif isinstance(value, float) and value.is_integer():
        result = int(value)
    elif isinstance(value, str) and re.fullmatch(r"[+-]?\d+", value.strip()):
        result = int(value.strip())
    else:
        raise ValidationError(f"{field}: ожидается целое число")
    if minimum is not None and result < minimum:
        raise ValidationError(f"{field}: значение должно быть не меньше {minimum}")
    if maximum is not None and result > maximum:
        raise ValidationError(f"{field}: значение должно быть не больше {maximum}")
    return result


def _number(value: Any, field: str, *, minimum: float | None = None) -> float:
    if isinstance(value, bool):
        raise ValidationError(f"{field}: ожидается число")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(f"{field}: ожидается число") from exc
    if not math.isfinite(result):
        raise ValidationError(f"{field}: число должно быть конечным")
    if minimum is not None and result < minimum:
        raise ValidationError(f"{field}: значение должно быть не меньше {minimum}")
    return result


def _date(value: Any) -> str:
    if isinstance(value, date):
        return value.isoformat()
    if not isinstance(value, str):
        raise ValidationError("booking_date: ожидается дата в формате YYYY-MM-DD")
    try:
        return date.fromisoformat(value.strip()).isoformat()
    except ValueError as exc:
        raise ValidationError("booking_date: ожидается дата в формате YYYY-MM-DD") from exc


def _status(value: Any) -> str:
    allowed = {"new", "confirmed", "cancelled", "completed"}
    if not isinstance(value, str) or value not in allowed:
        raise ValidationError("status: недопустимое значение")
    return value


class GuideCreate(RecordCreate):
    @classmethod
    def validate(cls, data: Any) -> GuideCreate:
        values = _object(data)
        return cls(
            {
                "full_name": _string(values.get("full_name"), "full_name", min_length=2, max_length=120),
                "phone": _string(values.get("phone"), "phone", min_length=5, max_length=30),
                "email": _email(values.get("email")),
                "experience_years": _integer(
                    values.get("experience_years"), "experience_years", minimum=0, maximum=80
                ),
            }
        )


class ClientCreate(RecordCreate):
    @classmethod
    def validate(cls, data: Any) -> ClientCreate:
        values = _object(data)
        return cls(
            {
                "full_name": _string(values.get("full_name"), "full_name", min_length=2, max_length=120),
                "phone": _string(values.get("phone"), "phone", min_length=5, max_length=30),
                "email": _email(values.get("email")),
            }
        )


class TourCreate(RecordCreate):
    @classmethod
    def validate(cls, data: Any) -> TourCreate:
        values = _object(data)
        return cls(
            {
                "guide_id": _integer(values.get("guide_id"), "guide_id", minimum=1),
                "name": _string(values.get("name"), "name", min_length=2, max_length=160),
                "description": _string(
                    values.get("description"), "description", min_length=2, max_length=2000
                ),
                "meeting_point": _string(
                    values.get("meeting_point"), "meeting_point", min_length=2, max_length=200
                ),
                "duration_minutes": _integer(
                    values.get("duration_minutes"), "duration_minutes", minimum=1
                ),
                "price": _number(values.get("price"), "price", minimum=0),
                "max_participants": _integer(
                    values.get("max_participants"), "max_participants", minimum=1
                ),
            }
        )


class BookingCreate(RecordCreate):
    @classmethod
    def validate(cls, data: Any) -> BookingCreate:
        values = _object(data)
        return cls(
            {
                "tour_id": _integer(values.get("tour_id"), "tour_id", minimum=1),
                "client_id": _integer(values.get("client_id"), "client_id", minimum=1),
                "booking_date": _date(values.get("booking_date")),
                "participants_count": _integer(
                    values.get("participants_count"), "participants_count", minimum=1
                ),
                "status": _status(values.get("status")),
            }
        )

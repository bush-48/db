from dataclasses import dataclass

from pydantic import BaseModel

from .schemas import BookingCreate, ClientCreate, GuideCreate, TourCreate


@dataclass(frozen=True)
class FieldSpec:
    name: str
    label: str
    kind: str = "text"
    minimum: float | None = None
    maximum: float | None = None
    step: str | None = None
    options: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class TableSpec:
    name: str
    title: str
    singular_title: str
    fields: tuple[FieldSpec, ...]
    schema: type[BaseModel]

    @property
    def columns(self) -> tuple[str, ...]:
        return ("id",) + tuple(field.name for field in self.fields)


TABLE_CONFIGS: dict[str, TableSpec] = {
    "guides": TableSpec(
        name="guides",
        title="Гиды",
        singular_title="гид",
        schema=GuideCreate,
        fields=(
            FieldSpec("full_name", "ФИО"),
            FieldSpec("phone", "Телефон", "tel"),
            FieldSpec("email", "Email", "email"),
            FieldSpec("experience_years", "Опыт работы, лет", "number", minimum=0, maximum=80, step="1"),
        ),
    ),
    "tours": TableSpec(
        name="tours",
        title="Экскурсии",
        singular_title="экскурсия",
        schema=TourCreate,
        fields=(
            FieldSpec("guide_id", "ID гида", "number", minimum=1, step="1"),
            FieldSpec("name", "Название"),
            FieldSpec("description", "Описание", "textarea"),
            FieldSpec("meeting_point", "Место встречи"),
            FieldSpec("duration_minutes", "Длительность, минут", "number", minimum=1, step="1"),
            FieldSpec("price", "Цена", "number", minimum=0, step="0.01"),
            FieldSpec("max_participants", "Максимум участников", "number", minimum=1, step="1"),
        ),
    ),
    "clients": TableSpec(
        name="clients",
        title="Клиенты",
        singular_title="клиент",
        schema=ClientCreate,
        fields=(
            FieldSpec("full_name", "ФИО"),
            FieldSpec("phone", "Телефон", "tel"),
            FieldSpec("email", "Email", "email"),
        ),
    ),
    "bookings": TableSpec(
        name="bookings",
        title="Бронирования",
        singular_title="бронирование",
        schema=BookingCreate,
        fields=(
            FieldSpec("tour_id", "ID экскурсии", "number", minimum=1, step="1"),
            FieldSpec("client_id", "ID клиента", "number", minimum=1, step="1"),
            FieldSpec("booking_date", "Дата бронирования", "date"),
            FieldSpec("participants_count", "Количество участников", "number", minimum=1, step="1"),
            FieldSpec(
                "status",
                "Статус",
                "select",
                options=(
                    ("new", "Новое"),
                    ("confirmed", "Подтверждено"),
                    ("cancelled", "Отменено"),
                    ("completed", "Завершено"),
                ),
            ),
        ),
    ),
}

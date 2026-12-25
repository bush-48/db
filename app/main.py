import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, ValidationError
from starlette.datastructures import UploadFile as StarletteUploadFile

from .database import create_record as insert_record
from .database import import_records as import_table_records
from .database import init_db, list_records
from .schemas import BookingCreate, ClientCreate, GuideCreate, TourCreate
from .tables import TABLE_CONFIGS, TableSpec
from .xml_utils import records_from_xml, records_to_xml

APP_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(APP_DIR / "templates"))


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db(seed=True)
    yield


app = FastAPI(title="Excursion Bureau", version="0.1.0", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=str(APP_DIR / "static")), name="static")


def spec_or_404(table_name: str) -> TableSpec:
    try:
        return TABLE_CONFIGS[table_name]
    except KeyError as exc:
        raise HTTPException(status_code=404, detail="Таблица не найдена") from exc


def api_insert(table_name: str, payload: BaseModel) -> dict[str, Any]:
    try:
        return insert_record(table_name, payload)
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail=f"Не удалось сохранить запись: {exc}") from exc


def validation_message(exc: ValidationError) -> str:
    messages = []
    for error in exc.errors():
        location = ".".join(str(part) for part in error["loc"])
        messages.append(f"{location}: {error['msg']}")
    return "; ".join(messages)


def template_response(name: str, context: dict[str, Any], *, status_code: int = 200):
    try:
        return templates.TemplateResponse(
            request=context["request"],
            name=name,
            context=context,
            status_code=status_code,
        )
    except TypeError:
        return templates.TemplateResponse(name, context, status_code=status_code)


def render_record_form(
    request: Request,
    spec: TableSpec,
    values: dict[str, str],
    *,
    error: str | None = None,
    status_code: int = 200,
):
    return template_response(
        "record_form.html",
        {"request": request, "spec": spec, "values": values, "error": error},
        status_code=status_code,
    )


@app.get("/")
def index(request: Request):
    tables = [
        {"spec": spec, "count": len(list_records(spec.name))}
        for spec in TABLE_CONFIGS.values()
    ]
    return template_response("index.html", {"request": request, "tables": tables})


@app.get("/api/guides")
def get_guides():
    return list_records("guides")


@app.post("/api/guides", status_code=201)
def add_guide(payload: GuideCreate):
    return api_insert("guides", payload)


@app.get("/api/tours")
def get_tours():
    return list_records("tours")


@app.post("/api/tours", status_code=201)
def add_tour(payload: TourCreate):
    return api_insert("tours", payload)


@app.get("/api/clients")
def get_clients():
    return list_records("clients")


@app.post("/api/clients", status_code=201)
def add_client(payload: ClientCreate):
    return api_insert("clients", payload)


@app.get("/api/bookings")
def get_bookings():
    return list_records("bookings")


@app.post("/api/bookings", status_code=201)
def add_booking(payload: BookingCreate):
    return api_insert("bookings", payload)


@app.get("/records/{table_name}")
def records_page(request: Request, table_name: str):
    spec = spec_or_404(table_name)
    return template_response(
        "records.html",
        {
            "request": request,
            "spec": spec,
            "rows": list_records(spec.name),
            "created": request.query_params.get("created"),
        },
    )


@app.get("/records/{table_name}/new")
def new_record_page(request: Request, table_name: str):
    spec = spec_or_404(table_name)
    return render_record_form(request, spec, {})


@app.post("/records/{table_name}/new")
async def create_record_page(request: Request, table_name: str):
    spec = spec_or_404(table_name)
    form = await request.form()
    values = {field.name: str(form.get(field.name, "") or "") for field in spec.fields}
    try:
        payload = spec.schema.model_validate(values)
        insert_record(spec.name, payload)
    except ValidationError as exc:
        return render_record_form(
            request,
            spec,
            values,
            error=validation_message(exc),
            status_code=422,
        )
    except sqlite3.IntegrityError as exc:
        return render_record_form(
            request,
            spec,
            values,
            error=f"Не удалось сохранить запись: {exc}",
            status_code=409,
        )
    return RedirectResponse(url=f"/records/{spec.name}?created=1", status_code=303)


@app.get("/xml")
def xml_page(request: Request):
    return template_response(
        "xml_index.html",
        {"request": request, "specs": list(TABLE_CONFIGS.values())},
    )


@app.get("/xml/export/{table_name}")
def export_table(table_name: str):
    spec = spec_or_404(table_name)
    content = records_to_xml(spec, list_records(spec.name))
    return Response(
        content=content,
        media_type="application/xml",
        headers={"Content-Disposition": f'attachment; filename="{table_name}.xml"'},
    )


@app.post("/api/xml/import/{table_name}", status_code=201)
async def import_table_api(table_name: str, file: UploadFile = File(...)):
    spec = spec_or_404(table_name)
    try:
        records = records_from_xml(spec, await file.read())
        imported = import_table_records(spec.name, records)
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail=f"Ошибка импорта: {exc}") from exc
    except (ValueError, ValidationError) as exc:
        raise HTTPException(status_code=400, detail=f"Ошибка импорта: {exc}") from exc
    return {"table": spec.name, "imported": imported}


@app.post("/xml/import")
async def import_table_form(request: Request):
    form = await request.form()
    spec = spec_or_404(str(form.get("table_name", "")))
    upload = form.get("file")
    if not isinstance(upload, StarletteUploadFile):
        return template_response(
            "xml_result.html",
            {"request": request, "spec": spec, "error": "Выберите XML-файл"},
            status_code=400,
        )
    try:
        records = records_from_xml(spec, await upload.read())
        imported = import_table_records(spec.name, records)
    except sqlite3.IntegrityError as exc:
        return template_response(
            "xml_result.html",
            {"request": request, "spec": spec, "error": f"Ошибка импорта: {exc}"},
            status_code=409,
        )
    except (ValueError, ValidationError) as exc:
        return template_response(
            "xml_result.html",
            {"request": request, "spec": spec, "error": f"Ошибка импорта: {exc}"},
            status_code=400,
        )
    return template_response(
        "xml_result.html",
        {"request": request, "spec": spec, "imported": imported},
    )

import os
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from .tables import TABLE_CONFIGS, TableSpec

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = BASE_DIR / "data" / "excursion_bureau.db"
SCHEMA_PATH = BASE_DIR / "db" / "schema.sql"
SEED_PATH = BASE_DIR / "db" / "seed.sql"


def get_db_path() -> Path:
    return Path(os.environ.get("DATABASE_PATH", str(DEFAULT_DB_PATH)))


def connect(db_path: str | Path | None = None) -> sqlite3.Connection:
    path = Path(db_path) if db_path is not None else get_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(db_path: str | Path | None = None, *, seed: bool = True) -> Path:
    path = Path(db_path) if db_path is not None else get_db_path()
    connection = connect(path)
    try:
        with connection:
            connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
            if seed:
                connection.executescript(SEED_PATH.read_text(encoding="utf-8"))
    finally:
        connection.close()
    return path


def _insert(
    connection: sqlite3.Connection,
    spec: TableSpec,
    values: dict[str, Any],
    record_id: int | None = None,
) -> int:
    columns = [field.name for field in spec.fields]
    parameters = [values[field.name] for field in spec.fields]
    if record_id is not None:
        columns.insert(0, "id")
        parameters.insert(0, record_id)
    placeholders = ", ".join("?" for _ in columns)
    cursor = connection.execute(
        f"INSERT INTO {spec.name} ({', '.join(columns)}) VALUES ({placeholders})",
        parameters,
    )
    return int(cursor.lastrowid)


def _select_by_id(connection: sqlite3.Connection, spec: TableSpec, record_id: int) -> dict[str, Any]:
    row = connection.execute(
        f"SELECT {', '.join(spec.columns)} FROM {spec.name} WHERE id = ?",
        (record_id,),
    ).fetchone()
    return dict(row)


def list_records(table_name: str) -> list[dict[str, Any]]:
    spec = TABLE_CONFIGS[table_name]
    with closing(connect()) as connection:
        rows = connection.execute(
            f"SELECT {', '.join(spec.columns)} FROM {spec.name} ORDER BY id"
        ).fetchall()
    return [dict(row) for row in rows]


def create_record(table_name: str, data: BaseModel | dict[str, Any]) -> dict[str, Any]:
    spec = TABLE_CONFIGS[table_name]
    payload = data.model_dump(mode="json") if isinstance(data, BaseModel) else dict(data)
    values = spec.schema.model_validate(payload).model_dump(mode="json")
    with closing(connect()) as connection:
        with connection:
            record_id = _insert(connection, spec, values)
            row = _select_by_id(connection, spec, record_id)
    return row


def import_records(table_name: str, records: list[dict[str, Any]]) -> int:
    spec = TABLE_CONFIGS[table_name]
    prepared: list[tuple[int | None, dict[str, Any]]] = []
    for record in records:
        values = dict(record)
        raw_id = values.pop("id", None)
        record_id = None if raw_id in (None, "") else int(raw_id)
        if record_id is not None and record_id <= 0:
            raise ValueError("ID записи должен быть положительным числом")
        prepared.append((record_id, spec.schema.model_validate(values).model_dump(mode="json")))
    with closing(connect()) as connection:
        with connection:
            for record_id, values in prepared:
                _insert(connection, spec, values, record_id)
    return len(prepared)

import xml.etree.ElementTree as ET
from typing import Any

from .tables import TableSpec


def records_to_xml(spec: TableSpec, records: list[dict[str, Any]]) -> bytes:
    root = ET.Element("table", {"name": spec.name})
    for record in records:
        row = ET.SubElement(root, "row")
        for column in spec.columns:
            element = ET.SubElement(row, column)
            value = record.get(column)
            element.text = "" if value is None else str(value)
    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def records_from_xml(spec: TableSpec, content: bytes) -> list[dict[str, Any]]:
    if b"<!DOCTYPE" in content.upper():
        raise ValueError("DOCTYPE в XML не поддерживается")
    try:
        root = ET.fromstring(content)
    except ET.ParseError as exc:
        raise ValueError("Некорректный XML-документ") from exc
    if root.tag != "table" or root.get("name") != spec.name:
        raise ValueError(f"Ожидался XML для таблицы {spec.name}")
    allowed = set(spec.columns)
    required = {field.name for field in spec.fields}
    records: list[dict[str, Any]] = []
    for row in root.findall("row"):
        values: dict[str, Any] = {}
        for child in row:
            if child.tag not in allowed:
                raise ValueError(f"Неизвестное поле XML: {child.tag}")
            values[child.tag] = child.text or ""
        missing = required - set(values)
        if missing:
            raise ValueError(f"Не заполнены поля: {', '.join(sorted(missing))}")
        records.append(values)
    return records

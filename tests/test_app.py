import xml.etree.ElementTree as ET

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "test.db"))
    with TestClient(app) as test_client:
        yield test_client


def test_seeded_tables_contain_related_records(client):
    expected_counts = {"guides": 2, "tours": 2, "clients": 2, "bookings": 2}
    for table, count in expected_counts.items():
        response = client.get(f"/api/{table}")
        assert response.status_code == 200
        assert len(response.json()) == count

    bookings = client.get("/api/bookings").json()
    tours = client.get("/api/tours").json()
    clients = client.get("/api/clients").json()
    assert {row["tour_id"] for row in bookings} <= {row["id"] for row in tours}
    assert {row["client_id"] for row in bookings} <= {row["id"] for row in clients}


def test_create_records_in_all_tables(client):
    guide = client.post(
        "/api/guides",
        json={
            "full_name": "Ольга Козлова",
            "phone": "+7 900 000-00-01",
            "email": "olga.kozlova@example.com",
            "experience_years": 3,
        },
    )
    assert guide.status_code == 201
    guide_id = guide.json()["id"]

    client_record = client.post(
        "/api/clients",
        json={
            "full_name": "Сергей Соколов",
            "phone": "+7 900 000-00-02",
            "email": "sergey.sokov@example.com",
        },
    )
    assert client_record.status_code == 201
    client_id = client_record.json()["id"]

    tour = client.post(
        "/api/tours",
        json={
            "guide_id": guide_id,
            "name": "Ночная экскурсия",
            "description": "Экскурсия по освещённым фасадам и набережной.",
            "meeting_point": "Набережная, 5",
            "duration_minutes": 90,
            "price": 1800.50,
            "max_participants": 12,
        },
    )
    assert tour.status_code == 201
    tour_id = tour.json()["id"]

    booking = client.post(
        "/api/bookings",
        json={
            "tour_id": tour_id,
            "client_id": client_id,
            "booking_date": "2026-07-01",
            "participants_count": 2,
            "status": "confirmed",
        },
    )
    assert booking.status_code == 201
    booking_id = booking.json()["id"]

    assert guide_id in {row["id"] for row in client.get("/api/guides").json()}
    assert client_id in {row["id"] for row in client.get("/api/clients").json()}
    assert tour_id in {row["id"] for row in client.get("/api/tours").json()}
    assert booking_id in {row["id"] for row in client.get("/api/bookings").json()}


def test_html_form_creates_a_record(client):
    form_page = client.get("/records/guides/new")
    assert form_page.status_code == 200
    assert '<form method="post"' in form_page.text
    assert 'name="full_name"' in form_page.text

    response = client.post(
        "/records/guides/new",
        data={
            "full_name": "Новый Гид",
            "phone": "+7 900 111-22-33",
            "email": "new.guide@example.com",
            "experience_years": "4",
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/records/guides?created=1"
    assert "new.guide@example.com" in {
        row["email"] for row in client.get("/api/guides").json()
    }


def test_html_form_returns_validation_errors(client):
    response = client.post(
        "/records/clients/new",
        data={"full_name": "А", "phone": "1", "email": "invalid"},
    )
    assert response.status_code == 422
    assert "error" in response.text


def test_xml_export_and_import(client):
    exported = client.get("/xml/export/clients")
    assert exported.status_code == 200
    assert exported.headers["content-type"].startswith("application/xml")

    root = ET.fromstring(exported.content)
    for row in root.findall("row"):
        row.find("id").text = str(int(row.find("id").text) + 100)
        email = row.find("email")
        email.text = email.text.replace("@example.com", "@imported.example")
    content = ET.tostring(root, encoding="utf-8", xml_declaration=True)

    imported = client.post(
        "/api/xml/import/clients",
        files={"file": ("clients.xml", content, "application/xml")},
    )
    assert imported.status_code == 201
    assert imported.json() == {"table": "clients", "imported": 2}
    assert len(client.get("/api/clients").json()) == 4


def test_xml_import_rolls_back_duplicate_ids(client):
    exported = client.get("/xml/export/guides").content
    response = client.post(
        "/api/xml/import/guides",
        files={"file": ("guides.xml", exported, "application/xml")},
    )
    assert response.status_code == 409
    assert len(client.get("/api/guides").json()) == 2


def test_api_validation_errors(client):
    response = client.post(
        "/api/guides",
        json={
            "full_name": "Тестовый Гид",
            "phone": "+7 900 000-00-03",
            "email": "invalid",
            "experience_years": 2,
        },
    )
    assert response.status_code == 422
    assert "email" in response.json()["detail"]

    malformed = client.post(
        "/api/guides",
        content="{",
        headers={"Content-Type": "application/json"},
    )
    assert malformed.status_code == 400


def test_unknown_table_returns_404(client):
    assert client.get("/api/unknown").status_code == 404
    assert client.get("/records/unknown").status_code == 404
    assert client.get("/xml/export/unknown").status_code == 404

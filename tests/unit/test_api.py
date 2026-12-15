from fastapi.testclient import TestClient

from runmyday.web.app import create_app


def test_home_page_uses_the_section_names(settings, clock):
    client = TestClient(create_app(settings, clock=clock))
    page = client.get("/")
    assert page.status_code == 200
    assert "People waiting on you" in page.text
    assert "Deadlines and admin" in page.text
    assert "Pipeline closing this month" in page.text
    assert ">Refresh<" in page.text


def test_briefing_endpoint_labels_sample_data(settings, clock):
    client = TestClient(create_app(settings, clock=clock))
    response = client.get("/api/briefing")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    body = response.json()
    assert body["sample_data"] is True
    assert "fictional" in body["sample_notice"]
    assert body["greeting"] == "Good morning, Alex."
    assert body["date_label"] == "Monday 15 June 2026"
    assert any(item["event_id"] == "evt_pembroke" for item in body["today"])
    assert {source["status"] for source in body["sources"]} == {"ok"}


def test_health(settings, clock):
    client = TestClient(create_app(settings, clock=clock))
    assert client.get("/api/health").json()["status"] == "ok"

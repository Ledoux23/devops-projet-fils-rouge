
import pytest
import app as application


@pytest.fixture
def client():
    application.app.config["TESTING"] = True

    with application.app.test_client() as client:
        yield client


def test_homepage_returns_200(client):
    response = client.get("/")

    assert response.status_code == 200


def test_homepage_displays_company_name(client):
    response = client.get("/")

    assert b"IC GROUP" in response.data


def test_application_links_use_environment_urls(client, monkeypatch):
    monkeypatch.setattr(
        application, "ODOO_URL", "http://odoo.icgroup.local"
    )
    monkeypatch.setattr(
        application, "PGADMIN_URL", "http://pgadmin.icgroup.local"
    )

    response = client.get("/")
    html = response.data.decode("utf-8")

    assert 'href="http://odoo.icgroup.local"' in html
    assert 'href="http://pgadmin.icgroup.local"' in html

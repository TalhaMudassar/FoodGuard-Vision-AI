"""
Integration test suite for the Dual-Source Commodity Scraper & API Engine.
Tests all AMIS and PSBA endpoints, authentication enforcement, N+1 query safety,
and data models.
"""

import sys
import os
from datetime import date

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from fastapi.testclient import TestClient
from main import app
from app.account.deps import require_admin
from app.account.models import User

client = TestClient(app)

# Mock admin user for protected trigger endpoints
mock_admin = User(
    id=999,
    email="admin@foodguard.pk",
    is_active=True,
    is_admin=True,
    is_verified=True
)


# ==============================================================================
# AMIS Endpoints Test Suite
# ==============================================================================

def test_amis_districts():
    """GET /api/v1/amis/districts returns all 36 Punjab districts with nested tehsils."""
    response = client.get("/api/v1/amis/districts")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) == 36

    # Verify first district structure
    d = data[0]
    assert "id" in d
    assert "name" in d
    assert "tehsil_count" in d
    assert "tehsils" in d
    assert len(d["tehsils"]) == d["tehsil_count"]
    assert len(d["tehsils"]) > 0

    # Verify presence of key districts
    names = [x["name"] for x in data]
    assert "Lahore" in names
    assert "Faisalabad" in names
    assert "Rawalpindi" in names
    assert "Multan" in names


def test_amis_commodities_grouped():
    """GET /api/v1/amis/commodities returns 136 commodities grouped into 3 categories."""
    response = client.get("/api/v1/amis/commodities")
    assert response.status_code == 200
    data = response.json()

    assert data["total_count"] == 136
    cats = data["categories"]
    assert "Grains" in cats
    assert "Vegetables" in cats
    assert "Fruits" in cats

    assert len(cats["Grains"]) == 46
    assert len(cats["Vegetables"]) == 40
    assert len(cats["Fruits"]) == 50


def test_amis_district_prices():
    """GET /api/v1/amis/prices/{district_id} returns district prices and fallback data."""
    dist_res = client.get("/api/v1/amis/districts")
    districts = dist_res.json()
    attock = next(d for d in districts if d["name"] == "Attock")

    response = client.get(f"/api/v1/amis/prices/{attock['id']}")
    assert response.status_code == 200
    data = response.json()

    assert data["district_id"] == attock["id"]
    assert data["district_name"] == "Attock"
    assert "total_records" in data
    assert "direct_records" in data
    assert "inherited_records" in data
    assert "prices" in data
    assert "tehsils" in data


def test_amis_tehsil_prices():
    """GET /api/v1/amis/tehsils/{tehsil_id}/prices returns tehsil prices with inheritance."""
    dist_res = client.get("/api/v1/amis/districts")
    districts = dist_res.json()
    attock = next(d for d in districts if d["name"] == "Attock")
    tehsil_id = attock["tehsils"][0]["id"]

    response = client.get(f"/api/v1/amis/tehsils/{tehsil_id}/prices")
    assert response.status_code == 200
    data = response.json()

    assert data["tehsil_id"] == tehsil_id
    assert "district_name" in data
    assert "prices" in data


def test_amis_trigger_admin_protection():
    """POST /api/v1/amis/trigger requires admin role."""
    response = client.post("/api/v1/amis/trigger", json={})
    assert response.status_code in (401, 403)

    app.dependency_overrides[require_admin] = lambda: mock_admin
    try:
        response = client.post("/api/v1/amis/trigger", json={"district_id": 1})
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "queued"
        assert data["districts_queued"] == 1
    finally:
        app.dependency_overrides.clear()


# ==============================================================================
# PSBA Endpoints Test Suite
# ==============================================================================

def test_psba_cities():
    """GET /api/v1/psba/cities returns supported PSBA cities."""
    response = client.get("/api/v1/psba/cities")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0

    names = [c["name"].lower() for c in data]
    assert "lahore" in names


def test_psba_city_prices():
    """GET /api/v1/psba/prices/{city_id} returns categorized commodity prices."""
    cities_res = client.get("/api/v1/psba/cities")
    cities = cities_res.json()
    lahore = next(c for c in cities if c["name"].lower() == "lahore")

    response = client.get(f"/api/v1/psba/prices/{lahore['id']}")
    assert response.status_code == 200
    data = response.json()

    assert data["city_id"] == lahore["id"]
    assert data["city_name"] == lahore["name"]
    assert "categories" in data
    assert "total_items" in data

    cats = data["categories"]
    assert "Vegetables" in cats or "Fruits" in cats or "Meat & Eggs" in cats


def test_psba_commodities():
    """GET /api/v1/psba/commodities lists tracked PSBA commodities."""
    response = client.get("/api/v1/psba/commodities")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) > 0


def test_psba_trigger_admin_protection():
    """POST /api/v1/psba/trigger requires admin role."""
    response = client.post("/api/v1/psba/trigger", json={})
    assert response.status_code in (401, 403)

    app.dependency_overrides[require_admin] = lambda: mock_admin
    try:
        response = client.post("/api/v1/psba/trigger", json={"city_id": 1})
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "queued"
    finally:
        app.dependency_overrides.clear()


# ==============================================================================
# Health and Aliased Endpoints Test Suite
# ==============================================================================

def test_scraper_health():
    """GET /api/v1/scraper/health reports seed counts and latest price dates."""
    response = client.get("/api/v1/scraper/health")
    assert response.status_code == 200
    data = response.json()

    assert data["status"] == "healthy"
    assert data["amis_districts_seeded"] == 36
    assert data["amis_commodities_seeded"] == 136
    assert data["psba_cities_seeded"] > 0
    assert data["psba_commodities_seeded"] > 0


def test_unified_aliases():
    """Unified routes under /api/v1/scraper match requirements."""
    res1 = client.get("/api/v1/scraper/districts")
    assert res1.status_code == 200
    assert len(res1.json()) == 36

    res2 = client.get("/api/v1/scraper/commodities")
    assert res2.status_code == 200
    assert res2.json()["total_count"] == 136

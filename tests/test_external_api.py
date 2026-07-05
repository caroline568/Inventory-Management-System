"""
Tests for app/external_api.py.

Network calls are mocked with monkeypatch so the test suite is fast,
deterministic, and doesn't depend on OpenFoodFacts being reachable.
"""
import pytest
import requests
from app import external_api


class _FakeResponse:
    def __init__(self, json_data, status_code=200):
        self._json_data = json_data
        self.status_code = status_code

    def json(self):
        return self._json_data

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


def test_fetch_product_by_barcode_found(monkeypatch):
    fake_payload = {
        "status": 1,
        "product": {
            "product_name": "Peanut Butter",
            "brands": "Nutty Co",
            "categories": "Spreads,Breakfast",
            "image_front_url": "http://example.com/img.jpg",
        },
    }

    def fake_get(url, timeout=None, params=None, headers=None):
        return _FakeResponse(fake_payload)

    monkeypatch.setattr(external_api.requests, "get", fake_get)

    result = external_api.fetch_product_by_barcode("123456")
    assert result["name"] == "Peanut Butter"
    assert result["brand"] == "Nutty Co"
    assert result["category"] == "Spreads"
    assert result["barcode"] == "123456"


def test_fetch_product_by_barcode_not_found(monkeypatch):
    def fake_get(url, timeout=None, params=None, headers=None):
        return _FakeResponse({"status": 0})

    monkeypatch.setattr(external_api.requests, "get", fake_get)

    result = external_api.fetch_product_by_barcode("000000")
    assert result is None


def test_fetch_product_by_barcode_network_error(monkeypatch):
    def fake_get(url, timeout=None, params=None, headers=None):
        raise requests.ConnectionError("no network")

    monkeypatch.setattr(external_api.requests, "get", fake_get)

    with pytest.raises(external_api.ExternalAPIError):
        external_api.fetch_product_by_barcode("123456")


def test_search_products_by_name(monkeypatch):
    fake_payload = {
        "products": [
            {"product_name": "Rice A", "brands": "Brand A", "categories": "Grains"},
            {"product_name": "Rice B", "brands": "Brand B", "categories": "Grains"},
        ]
    }

    def fake_get(url, params=None, timeout=None, headers=None):
        return _FakeResponse(fake_payload)

    monkeypatch.setattr(external_api.requests, "get", fake_get)

    results = external_api.search_products_by_name("rice")
    assert len(results) == 2
    assert results[0]["name"] == "Rice A"
    assert results[1]["name"] == "Rice B"


def test_fetch_product_by_barcode_sends_custom_user_agent(monkeypatch):
    """OpenFoodFacts' docs require a custom User-Agent on every request —
    confirm we actually send one instead of relying on requests' default."""
    captured = {}

    def fake_get(url, params=None, headers=None, timeout=None):
        captured["headers"] = headers
        return _FakeResponse({"status": 0})

    monkeypatch.setattr(external_api.requests, "get", fake_get)
    external_api.fetch_product_by_barcode("123456")

    assert captured["headers"] is not None
    assert "User-Agent" in captured["headers"]
    assert captured["headers"]["User-Agent"] == external_api.USER_AGENT
    assert captured["headers"]["User-Agent"] != ""


def test_search_products_by_name_no_results(monkeypatch):
    def fake_get(url, params=None, timeout=None, headers=None):
        return _FakeResponse({"products": []})

    monkeypatch.setattr(external_api.requests, "get", fake_get)

    results = external_api.search_products_by_name("nonexistent")
    assert results == []

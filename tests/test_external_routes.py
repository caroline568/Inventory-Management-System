"""
Tests for the /items/lookup and /items/import routes.

These hit the Flask routes end-to-end but mock the underlying OpenFoodFacts
calls in app.external_api so no real network access is required.
"""
from app import external_api


def test_lookup_requires_param(client):
    response = client.get("/items/lookup")
    assert response.status_code == 400


def test_lookup_by_barcode_found(client, monkeypatch):
    monkeypatch.setattr(
        external_api,
        "fetch_product_by_barcode",
        lambda barcode: {"name": "Milk 500ml", "barcode": barcode, "brand": "DairyCo",
                          "category": "Dairy", "image_url": None},
    )
    response = client.get("/items/lookup", query_string={"barcode": "999"})
    assert response.status_code == 200
    assert response.get_json()["name"] == "Milk 500ml"


def test_lookup_by_barcode_not_found(client, monkeypatch):
    monkeypatch.setattr(external_api, "fetch_product_by_barcode", lambda barcode: None)
    response = client.get("/items/lookup", query_string={"barcode": "000"})
    assert response.status_code == 404


def test_lookup_external_api_failure(client, monkeypatch):
    def raise_error(barcode):
        raise external_api.ExternalAPIError("network down")

    monkeypatch.setattr(external_api, "fetch_product_by_barcode", raise_error)
    response = client.get("/items/lookup", query_string={"barcode": "000"})
    assert response.status_code == 502


def test_import_by_barcode_saves_item(client, monkeypatch):
    monkeypatch.setattr(
        external_api,
        "fetch_product_by_barcode",
        lambda barcode: {"name": "Sugar 1kg", "barcode": barcode, "brand": "SweetCo",
                          "category": "Groceries", "image_url": None},
    )
    response = client.post(
        "/items/import", json={"barcode": "555", "quantity": 12, "price": 150.0}
    )
    assert response.status_code == 201
    data = response.get_json()
    assert data["name"] == "Sugar 1kg"
    assert data["quantity"] == 12
    assert data["price"] == 150.0

    # Confirm it's actually persisted, i.e. reachable via normal GET.
    get_response = client.get(f"/items/{data['id']}")
    assert get_response.status_code == 200


def test_import_rejects_duplicate_barcode(client, monkeypatch, sample_item):
    monkeypatch.setattr(
        external_api,
        "fetch_product_by_barcode",
        lambda barcode: {"name": "Whatever", "barcode": sample_item["barcode"],
                          "brand": None, "category": None, "image_url": None},
    )
    response = client.post("/items/import", json={"barcode": sample_item["barcode"]})
    assert response.status_code == 409


def test_import_requires_barcode_or_name(client):
    response = client.post("/items/import", json={})
    assert response.status_code == 400

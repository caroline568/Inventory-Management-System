"""Tests for the CRUD routes in app/routes.py."""


def test_index_route(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "endpoints" in response.get_json()


def test_list_items_empty(client):
    response = client.get("/items")
    assert response.status_code == 200
    assert response.get_json() == []


def test_create_item(client):
    response = client.post(
        "/items",
        json={"name": "Cooking Oil 1L", "quantity": 5, "price": 420.0},
    )
    assert response.status_code == 201
    data = response.get_json()
    assert data["name"] == "Cooking Oil 1L"
    assert data["quantity"] == 5
    assert data["id"] is not None


def test_create_item_requires_name(client):
    response = client.post("/items", json={"quantity": 5})
    assert response.status_code == 400
    assert "error" in response.get_json()


def test_create_item_rejects_duplicate_barcode(client, sample_item):
    response = client.post(
        "/items",
        json={"name": "Duplicate Rice", "barcode": sample_item["barcode"]},
    )
    assert response.status_code == 409


def test_list_items_returns_created_items(client, sample_item):
    response = client.get("/items")
    assert response.status_code == 200
    data = response.get_json()
    assert len(data) == 1
    assert data[0]["id"] == sample_item["id"]


def test_list_items_filter_by_category(client, sample_item):
    response = client.get("/items", query_string={"category": "grocer"})
    assert response.status_code == 200
    assert len(response.get_json()) == 1

    response = client.get("/items", query_string={"category": "electronics"})
    assert response.status_code == 200
    assert response.get_json() == []


def test_get_item(client, sample_item):
    response = client.get(f"/items/{sample_item['id']}")
    assert response.status_code == 200
    assert response.get_json()["name"] == "Sample Rice 2kg"


def test_get_item_not_found(client):
    response = client.get("/items/999")
    assert response.status_code == 404


def test_update_item(client, sample_item):
    response = client.patch(
        f"/items/{sample_item['id']}",
        json={"quantity": 25, "price": 375.0},
    )
    assert response.status_code == 200
    data = response.get_json()
    assert data["quantity"] == 25
    assert data["price"] == 375.0
    # Unchanged fields stay the same
    assert data["name"] == "Sample Rice 2kg"


def test_update_item_not_found(client):
    response = client.patch("/items/999", json={"quantity": 1})
    assert response.status_code == 404


def test_delete_item(client, sample_item):
    response = client.delete(f"/items/{sample_item['id']}")
    assert response.status_code == 200

    response = client.get(f"/items/{sample_item['id']}")
    assert response.status_code == 404


def test_delete_item_not_found(client):
    response = client.delete("/items/999")
    assert response.status_code == 404

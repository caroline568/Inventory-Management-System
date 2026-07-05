"""Shared pytest fixtures for the test suite."""
import pytest
from app import create_app, db as _db


@pytest.fixture
def app():
    """Create a Flask app configured with an in-memory SQLite DB for each test."""
    test_app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        }
    )
    with test_app.app_context():
        _db.create_all()
        yield test_app
        _db.session.remove()
        _db.drop_all()


@pytest.fixture
def client(app):
    """A Flask test client for making requests without a running server."""
    return app.test_client()


@pytest.fixture
def sample_item(client):
    """Create a sample item and return its JSON representation."""
    response = client.post(
        "/items",
        json={
            "name": "Sample Rice 2kg",
            "barcode": "1234567890123",
            "brand": "TestBrand",
            "category": "Groceries",
            "quantity": 10,
            "price": 350.0,
        },
    )
    return response.get_json()

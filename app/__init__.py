"""
Application factory for the Inventory Management System.

Creates and configures the Flask app, initializes the database,
and registers the API blueprint.
"""
import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def create_app(test_config=None):
    """Flask application factory.

    Using an app factory (instead of a single global app object) makes it
    possible to spin up separate app instances for testing vs. running the
    dev server, each with its own database.
    """
    app = Flask(__name__)

    base_dir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    default_db_path = os.path.join(base_dir, "inventory.db")

    app.config.from_mapping(
        SECRET_KEY="dev",
        SQLALCHEMY_DATABASE_URI=f"sqlite:///{default_db_path}",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )

    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    from app.routes import bp as inventory_bp
    app.register_blueprint(inventory_bp)

    with app.app_context():
        db.create_all()

    @app.get("/")
    def index():
        return {
            "message": "Inventory Management System API",
            "endpoints": {
                "GET /items": "list all items",
                "GET /items/<id>": "get one item",
                "POST /items": "create an item",
                "PATCH /items/<id>": "update an item",
                "DELETE /items/<id>": "delete an item",
                "GET /items/lookup?barcode=<code>": "look up a product on OpenFoodFacts",
                "GET /items/lookup?name=<name>": "search products on OpenFoodFacts",
                "POST /items/import": "look up a product externally and save it to inventory",
            },
        }, 200

    return app

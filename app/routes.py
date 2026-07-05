"""API routes for the Inventory Management System."""
from flask import Blueprint, jsonify, request
from app import db
from app.models import Item
from app import external_api
from app.external_api import ExternalAPIError

bp = Blueprint("inventory", __name__, url_prefix="/items")


# ---------------------------------------------------------------------------
# CRUD routes
# ---------------------------------------------------------------------------

@bp.get("")
def list_items():
    """GET /items - list all inventory items. Supports ?category= and ?q= filters."""
    query = Item.query

    category = request.args.get("category")
    if category:
        query = query.filter(Item.category.ilike(f"%{category}%"))

    search = request.args.get("q")
    if search:
        query = query.filter(Item.name.ilike(f"%{search}%"))

    items = query.order_by(Item.id).all()
    return jsonify([item.to_dict() for item in items]), 200


@bp.get("/<int:item_id>")
def get_item(item_id):
    """GET /items/<id> - fetch a single item."""
    item = db.session.get(Item, item_id)
    if item is None:
        return jsonify({"error": f"Item {item_id} not found"}), 404
    return jsonify(item.to_dict()), 200


@bp.post("")
def create_item():
    """POST /items - create a new inventory item."""
    payload = request.get_json(silent=True) or {}

    if not payload.get("name"):
        return jsonify({"error": "'name' is required"}), 400

    if payload.get("barcode") and Item.query.filter_by(barcode=payload["barcode"]).first():
        return jsonify({"error": f"Item with barcode {payload['barcode']} already exists"}), 409

    item = Item(
        name=payload["name"],
        barcode=payload.get("barcode"),
        brand=payload.get("brand"),
        category=payload.get("category"),
        quantity=payload.get("quantity", 0),
        price=payload.get("price", 0.0),
        image_url=payload.get("image_url"),
    )
    db.session.add(item)
    db.session.commit()
    return jsonify(item.to_dict()), 201


@bp.patch("/<int:item_id>")
def update_item(item_id):
    """PATCH /items/<id> - partially update an existing item."""
    item = db.session.get(Item, item_id)
    if item is None:
        return jsonify({"error": f"Item {item_id} not found"}), 404

    payload = request.get_json(silent=True) or {}
    editable_fields = ("name", "barcode", "brand", "category", "quantity", "price", "image_url")

    for field in editable_fields:
        if field in payload:
            setattr(item, field, payload[field])

    db.session.commit()
    return jsonify(item.to_dict()), 200


@bp.delete("/<int:item_id>")
def delete_item(item_id):
    """DELETE /items/<id> - remove an item from inventory."""
    item = db.session.get(Item, item_id)
    if item is None:
        return jsonify({"error": f"Item {item_id} not found"}), 404

    db.session.delete(item)
    db.session.commit()
    return jsonify({"message": f"Item {item_id} deleted"}), 200


# ---------------------------------------------------------------------------
# External API (OpenFoodFacts) helper routes
# ---------------------------------------------------------------------------

@bp.get("/lookup")
def lookup_external():
    """GET /items/lookup?barcode=<code>  OR  /items/lookup?name=<name>

    Looks up product data on OpenFoodFacts WITHOUT saving it to inventory.
    This powers a "search before you add" UI: the employee sees the result(s)
    and decides whether to import.
    """
    barcode = request.args.get("barcode")
    name = request.args.get("name")

    if not barcode and not name:
        return jsonify({"error": "Provide a 'barcode' or 'name' query parameter"}), 400

    try:
        if barcode:
            product = external_api.fetch_product_by_barcode(barcode)
            if product is None:
                return jsonify({"error": f"No product found for barcode {barcode}"}), 404
            return jsonify(product), 200
        else:
            results = external_api.search_products_by_name(name)
            return jsonify(results), 200
    except ExternalAPIError as exc:
        return jsonify({"error": str(exc)}), 502


@bp.post("/import")
def import_external():
    """POST /items/import  body: {"barcode": "..."} or {"name": "..."}

    Looks up a product on OpenFoodFacts and saves it straight into inventory.
    Optional 'quantity' and 'price' can be supplied in the body since
    OpenFoodFacts doesn't know your store's stock levels or pricing.
    """
    payload = request.get_json(silent=True) or {}
    barcode = payload.get("barcode")
    name = payload.get("name")

    if not barcode and not name:
        return jsonify({"error": "Provide 'barcode' or 'name' in the request body"}), 400

    try:
        if barcode:
            product = external_api.fetch_product_by_barcode(barcode)
            if product is None:
                return jsonify({"error": f"No product found for barcode {barcode}"}), 404
        else:
            results = external_api.search_products_by_name(name, page_size=1)
            if not results:
                return jsonify({"error": f"No product found for name '{name}'"}), 404
            product = results[0]
    except ExternalAPIError as exc:
        return jsonify({"error": str(exc)}), 502

    if product.get("barcode") and Item.query.filter_by(barcode=product["barcode"]).first():
        return jsonify({"error": f"Item with barcode {product['barcode']} already exists"}), 409

    item = Item(
        name=product["name"],
        barcode=product.get("barcode"),
        brand=product.get("brand"),
        category=product.get("category"),
        image_url=product.get("image_url"),
        quantity=payload.get("quantity", 0),
        price=payload.get("price", 0.0),
    )
    db.session.add(item)
    db.session.commit()
    return jsonify(item.to_dict()), 201

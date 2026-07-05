"""
Command-line client for the Inventory Management System API.

This is a thin wrapper around the Flask REST API using `requests` —
it does NOT touch the database directly, so it exercises the exact
same code path a real frontend would.

Usage examples:
    python cli.py list
    python cli.py list --category snacks
    python cli.py view 3
    python cli.py add --name "Blue Band Margarine" --quantity 20 --price 250
    python cli.py update 3 --quantity 15
    python cli.py delete 3
    python cli.py lookup --barcode 5449000000996
    python cli.py lookup --name "peanut butter"
    python cli.py import --barcode 5449000000996 --quantity 10 --price 180
"""
import click
import requests

API_URL = "http://127.0.0.1:5000"


def _print_item(item):
    click.echo(
        f"#{item['id']:<4} {item['name']:<30} "
        f"barcode={item.get('barcode') or '-':<15} "
        f"qty={item['quantity']:<5} price={item['price']}"
    )


def _handle_response(response, success_codes=(200, 201)):
    try:
        data = response.json()
    except ValueError:
        click.echo(f"Error: server returned non-JSON response ({response.status_code})")
        return None
    if response.status_code not in success_codes:
        click.echo(f"Error [{response.status_code}]: {data.get('error', data)}")
        return None
    return data


@click.group()
@click.option("--api-url", default=API_URL, help="Base URL of the running API server.")
@click.pass_context
def cli(ctx, api_url):
    """Inventory Management System CLI."""
    ctx.ensure_object(dict)
    ctx.obj["api_url"] = api_url


@cli.command("list")
@click.option("--category", default=None, help="Filter by category (partial match).")
@click.option("--q", default=None, help="Filter by name (partial match).")
@click.pass_context
def list_items(ctx, category, q):
    """List all inventory items."""
    params = {k: v for k, v in {"category": category, "q": q}.items() if v}
    response = requests.get(f"{ctx.obj['api_url']}/items", params=params)
    data = _handle_response(response)
    if data is None:
        return
    if not data:
        click.echo("No items in inventory.")
        return
    for item in data:
        _print_item(item)


@cli.command("view")
@click.argument("item_id", type=int)
@click.pass_context
def view_item(ctx, item_id):
    """View a single item by ID."""
    response = requests.get(f"{ctx.obj['api_url']}/items/{item_id}")
    data = _handle_response(response)
    if data:
        for key, value in data.items():
            click.echo(f"{key}: {value}")


@cli.command("add")
@click.option("--name", required=True)
@click.option("--barcode", default=None)
@click.option("--brand", default=None)
@click.option("--category", default=None)
@click.option("--quantity", default=0, type=int)
@click.option("--price", default=0.0, type=float)
@click.pass_context
def add_item(ctx, name, barcode, brand, category, quantity, price):
    """Add a new item to inventory."""
    payload = {
        "name": name,
        "barcode": barcode,
        "brand": brand,
        "category": category,
        "quantity": quantity,
        "price": price,
    }
    response = requests.post(f"{ctx.obj['api_url']}/items", json=payload)
    data = _handle_response(response, success_codes=(201,))
    if data:
        click.echo("Created:")
        _print_item(data)


@cli.command("update")
@click.argument("item_id", type=int)
@click.option("--name", default=None)
@click.option("--barcode", default=None)
@click.option("--brand", default=None)
@click.option("--category", default=None)
@click.option("--quantity", default=None, type=int)
@click.option("--price", default=None, type=float)
@click.pass_context
def update_item(ctx, item_id, name, barcode, brand, category, quantity, price):
    """Update fields on an existing item (only provided fields are changed)."""
    payload = {
        k: v
        for k, v in {
            "name": name,
            "barcode": barcode,
            "brand": brand,
            "category": category,
            "quantity": quantity,
            "price": price,
        }.items()
        if v is not None
    }
    if not payload:
        click.echo("Nothing to update — provide at least one field.")
        return
    response = requests.patch(f"{ctx.obj['api_url']}/items/{item_id}", json=payload)
    data = _handle_response(response)
    if data:
        click.echo("Updated:")
        _print_item(data)


@cli.command("delete")
@click.argument("item_id", type=int)
@click.pass_context
def delete_item(ctx, item_id):
    """Delete an item from inventory."""
    response = requests.delete(f"{ctx.obj['api_url']}/items/{item_id}")
    data = _handle_response(response)
    if data:
        click.echo(data.get("message", "Deleted."))


@cli.command("lookup")
@click.option("--barcode", default=None)
@click.option("--name", default=None)
@click.pass_context
def lookup(ctx, barcode, name):
    """Look up a product on OpenFoodFacts without saving it."""
    if not barcode and not name:
        click.echo("Provide --barcode or --name.")
        return
    params = {k: v for k, v in {"barcode": barcode, "name": name}.items() if v}
    response = requests.get(f"{ctx.obj['api_url']}/items/lookup", params=params)
    data = _handle_response(response)
    if data is None:
        return
    results = data if isinstance(data, list) else [data]
    for product in results:
        click.echo(product)


@cli.command("import")
@click.option("--barcode", default=None)
@click.option("--name", default=None)
@click.option("--quantity", default=0, type=int)
@click.option("--price", default=0.0, type=float)
@click.pass_context
def import_item(ctx, barcode, name, quantity, price):
    """Look up a product externally and save it straight to inventory."""
    if not barcode and not name:
        click.echo("Provide --barcode or --name.")
        return
    payload = {"barcode": barcode, "name": name, "quantity": quantity, "price": price}
    response = requests.post(f"{ctx.obj['api_url']}/items/import", json=payload)
    data = _handle_response(response, success_codes=(201,))
    if data:
        click.echo("Imported:")
        _print_item(data)


if __name__ == "__main__":
    cli(obj={})

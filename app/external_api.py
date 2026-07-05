"""
Integration with the OpenFoodFacts API.

OpenFoodFacts is a free, open product database. We use it to supplement
inventory records with real product data by barcode or by name search,
so a store employee doesn't have to type in brand/category/image by hand.

Docs: https://openfoodfacts.github.io/openfoodfacts-server/api/

Notes on endpoint choice (verified against the docs above):
- Product-by-barcode uses the current, documented `/api/v2/product/` endpoint
  (the older `/api/v0/` path still works but is legacy and not recommended
  for new integrations).
- OpenFoodFacts has no full-text "search by name" endpoint in v2/v3 — their
  dedicated full-text search service (Search-a-licious) is a separate API
  with its own deployment. The legacy `/cgi/search.pl` endpoint still
  supports keyword search and is used here for name lookups; it's flagged
  by OpenFoodFacts as "not recommended for new integrations" but remains
  functional and is the simplest option for this use case.
- OpenFoodFacts asks every API client to send a descriptive User-Agent
  header, which we do on every request.
- Rate limits (per IP): 15 req/min for product reads, 10 req/min for
  search — fine for this app's manual, one-item-at-a-time lookups.
"""
import requests

BASE_URL = "https://world.openfoodfacts.org"
TIMEOUT = 10  # seconds

# OpenFoodFacts' docs ask every client to send a custom User-Agent in the
# form "AppName/Version (Contact)" instead of a library's default UA, to
# avoid being flagged/rate-limited as a bot. Swap in your own contact if
# you fork this for something beyond the lab assignment.
USER_AGENT = "KavaroInventoryApp/1.0 (contact: hello@kavaro.co.ke)"
HEADERS = {"User-Agent": USER_AGENT}


class ExternalAPIError(Exception):
    """Raised when the OpenFoodFacts API can't be reached or returns bad data."""


def fetch_product_by_barcode(barcode):
    """Look up a single product by barcode.

    Returns a normalized dict, or None if no product was found.
    Raises ExternalAPIError on network/parsing failure.
    """
    url = f"{BASE_URL}/api/v2/product/{barcode}.json"
    # Limit the response to just the fields we use (same pattern OpenFoodFacts'
    # own tutorial uses) instead of pulling back the full product record.
    params = {"fields": "code,product_name,generic_name,brands,categories,image_front_url,image_url"}
    try:
        response = requests.get(url, params=params, headers=HEADERS, timeout=TIMEOUT)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as exc:
        raise ExternalAPIError(f"Could not reach OpenFoodFacts: {exc}") from exc
    except ValueError as exc:
        raise ExternalAPIError("OpenFoodFacts returned invalid JSON") from exc

    if data.get("status") != 1 or "product" not in data:
        return None

    return _normalize_product(data["product"], barcode=barcode)


def search_products_by_name(name, page_size=5):
    """Search for products by name. Returns a list of normalized dicts."""
    url = f"{BASE_URL}/cgi/search.pl"
    params = {
        "search_terms": name,
        "search_simple": 1,
        "action": "process",
        "json": 1,
        "page_size": page_size,
    }
    try:
        response = requests.get(url, params=params, headers=HEADERS, timeout=TIMEOUT)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as exc:
        raise ExternalAPIError(f"Could not reach OpenFoodFacts: {exc}") from exc
    except ValueError as exc:
        raise ExternalAPIError("OpenFoodFacts returned invalid JSON") from exc

    products = data.get("products", [])
    return [_normalize_product(p) for p in products]


def _normalize_product(product, barcode=None):
    """Pull out just the fields our Item model cares about."""
    return {
        "name": product.get("product_name") or product.get("generic_name") or "Unknown product",
        "barcode": barcode or product.get("code"),
        "brand": product.get("brands"),
        "category": (product.get("categories") or "").split(",")[0].strip() or None,
        "image_url": product.get("image_front_url") or product.get("image_url"),
    }

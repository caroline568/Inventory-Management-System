# Inventory Management System

A Flask REST API for a retail company's admin portal, with CRUD operations
for inventory, live product lookups against the [OpenFoodFacts](https://world.openfoodfacts.org/)
API, a CLI client, and a pytest test suite.

## Task 1: The Problem

A small retail company needs an internal tool so employees can add, view,
edit, and delete inventory items, and pull in real product details (name,
brand, category, image) by barcode or product name instead of typing them
in by hand.

## Task 2: The Design

- **Flask REST API** (`app/`) — CRUD endpoints for inventory items, backed
  by SQLite via SQLAlchemy.
- **External API integration** (`app/external_api.py`) — wraps calls to
  OpenFoodFacts so the rest of the app never talks to `requests` directly.
- **CLI client** (`cli.py`) — a `click`-based command line tool that talks
  to the API exactly like a frontend would (same HTTP requests), so it
  doubles as a manual integration-testing tool.
- **Tests** (`tests/`) — pytest, using an in-memory SQLite DB per test and
  `monkeypatch` to mock external network calls so the suite is fast and
  deterministic.

### Project structure

```
inventory_management_system/
├── app/
│   ├── __init__.py       # app factory, DB init, blueprint registration
│   ├── models.py         # Item SQLAlchemy model
│   ├── routes.py         # CRUD + external API routes (Blueprint)
│   └── external_api.py   # OpenFoodFacts integration
├── tests/
│   ├── conftest.py       # pytest fixtures (app, client, sample_item)
│   ├── test_routes.py         # CRUD route tests
│   ├── test_external_api.py   # OpenFoodFacts integration unit tests (mocked)
│   └── test_external_routes.py# /items/lookup and /items/import route tests (mocked)
├── cli.py                # command-line client
├── run.py                # dev server entry point
├── requirements.txt
└── README.md
```

### Data model

| Field       | Type    | Notes                          |
|-------------|---------|---------------------------------|
| id          | int     | primary key, auto-increment    |
| name        | string  | required                       |
| barcode     | string  | optional, must be unique       |
| brand       | string  | optional                       |
| category    | string  | optional                       |
| quantity    | int     | default 0                      |
| price       | float   | default 0.0                    |
| image_url   | string  | optional                       |
| created_at  | datetime| auto-set                       |
| updated_at  | datetime| auto-updated on write          |

## Task 3: The Code — Setup

```bash
git clone <your-repo-url>
cd inventory_management_system
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

The API runs at `http://127.0.0.1:5000`. It creates `inventory.db`
(SQLite) automatically on first run.

### About the OpenFoodFacts integration

Verified against the [official OpenFoodFacts API docs](https://openfoodfacts.github.io/openfoodfacts-server/api/) (July 2026):

- **Barcode lookup** uses `GET /api/v2/product/<barcode>.json`. OpenFoodFacts'
  overview page lists **v3** as the version recommended for new integrations,
  but v2 is explicitly "still supported for backward compatibility" and is
  the version consistently used in OpenFoodFacts' own tutorial and cheatsheet
  for this exact call — the safer, better-documented choice.
- **Name search** uses the legacy `GET /cgi/search.pl` endpoint, because
  OpenFoodFacts has **no full-text search in its v2/v3 JSON API** — only
  structured field search. Their forward-looking replacement is a separate
  service called [Search-a-licious](https://search.openfoodfacts.org/),
  which wasn't practical to verify/integrate here. `/cgi/search.pl` is
  explicitly documented as still functional, just not the recommended path
  for brand-new integrations.
- **Every request sends a custom `User-Agent`** (`app/external_api.py` →
  `USER_AGENT`), since OpenFoodFacts asks all API clients to identify
  themselves this way instead of using a library's default — without it,
  requests risk being flagged and rate-limited as bot traffic. Swap in a
  real contact if you use this beyond the lab.
- **Rate limits** (per OpenFoodFacts, not enforced client-side here since a
  small inventory app is nowhere near them): 15 req/min/IP for product reads,
  10 req/min/IP for search queries.

### API Reference

| Method | Route                         | Description                                    |
|--------|--------------------------------|-------------------------------------------------|
| GET    | `/`                            | API info / route list                           |
| GET    | `/items`                       | List all items (`?category=`, `?q=` filters)     |
| GET    | `/items/<id>`                  | Get one item                                     |
| POST   | `/items`                       | Create an item                                   |
| PATCH  | `/items/<id>`                  | Update fields on an item                         |
| DELETE | `/items/<id>`                  | Delete an item                                   |
| GET    | `/items/lookup?barcode=<code>` | Look up a product on OpenFoodFacts (no save)     |
| GET    | `/items/lookup?name=<name>`    | Search products on OpenFoodFacts (no save)       |
| POST   | `/items/import`                | Look up a product externally **and** save it     |

**Create item** — `POST /items`
```json
{
  "name": "Cooking Oil 1L",
  "barcode": "5449000000996",
  "brand": "Fresh Fri",
  "category": "Groceries",
  "quantity": 20,
  "price": 420.0
}
```

**Import from OpenFoodFacts** — `POST /items/import`
```json
{ "barcode": "5449000000996", "quantity": 10, "price": 420.0 }
```
`quantity` and `price` are supplied by the store (OpenFoodFacts only
knows product info, not your stock levels or pricing) — everything else
(name, brand, category, image) is pulled in automatically.

### CLI Usage

The CLI talks to a running API server (start it with `python run.py` first).

```bash
python cli.py list
python cli.py list --category Groceries
python cli.py view 1
python cli.py add --name "Cooking Oil 1L" --quantity 20 --price 420 --category Groceries
python cli.py update 1 --quantity 15
python cli.py delete 1

# External API
python cli.py lookup --barcode 5449000000996
python cli.py lookup --name "peanut butter"
python cli.py import --barcode 5449000000996 --quantity 10 --price 420
```

## Task 4: Test and Debug

```bash
pytest -v
```

25 tests covering:
- Every CRUD route, including validation errors (missing name, duplicate
  barcode) and 404s for missing items.
- The OpenFoodFacts integration functions directly (found/not-found/network
  error cases), fully mocked — no real network calls in the suite.
- The `/items/lookup` and `/items/import` routes end-to-end, with the
  external API mocked so results are deterministic.

Run a single file: `pytest tests/test_routes.py -v`

## Task 5: Document and Maintain

- Git workflow: five sequential feature branches, each merged into `main`
  via pull request (regular merge commit) once its tests pass, then
  deleted — `feature/crud-routes` → `feature/openfoodfacts-integration` →
  `feature/cli-client` → `feature/test-suite` → `docs/readme`. See
  `setup_git_history.sh` / `GIT_PUSH_STEPS.md` for the exact commands.
- To extend: add new fields to `Item` in `models.py`, add them to
  `to_dict()` and the `editable_fields` tuple in `routes.py`, and add a
  matching CLI `--option` in `cli.py`.
- `inventory.db` is git-ignored — each environment builds its own local
  database on first run via `db.create_all()`.

## Notes on Design Decisions

- **SQLite + SQLAlchemy** instead of a plain in-memory list, so data
  survives a server restart and the model gains validation for free
  (unique barcode constraint, etc.).
- **App factory pattern** (`create_app()`) so tests get a fresh app +
  isolated in-memory database per test, without needing to spin up a real
  server or touch the dev database.
- **PATCH, not PUT**, for updates — employees usually change one field
  (e.g. restock quantity) and PATCH's partial-update semantics match that.
- **`/items/lookup` vs `/items/import`** are separate: lookup lets an
  employee preview a product before committing it to inventory; import
  does the lookup and save in one step for the common case.
- **OpenFoodFacts endpoint choices** (checked against the [official docs](https://openfoodfacts.github.io/openfoodfacts-server/api/)):
  barcode lookups use the current `/api/v2/product/` endpoint (not the
  older `/api/v0/`), and every request sends the `User-Agent` header
  OpenFoodFacts asks all API clients to include. Name search uses the
  legacy `/cgi/search.pl` endpoint — OpenFoodFacts has no full-text search
  in v2/v3 (their replacement, Search-a-licious, is a separate service
  with its own API), so `/cgi/search.pl` remains the simplest working
  option, even though OpenFoodFacts flags it as not recommended for new
  integrations. Rate limits are 15 req/min for product reads and 10
  req/min for search — fine for this app's one-at-a-time lookups.

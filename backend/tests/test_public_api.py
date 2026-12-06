from datetime import date, timedelta
import re


def test_health_and_pages_load(client):
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"

    pages = [
        "/",
        "/menu",
        "/about",
        "/gallery",
        "/reservation",
        "/contact",
        "/admin/login",
        "/admin/dashboard",
    ]
    referenced_assets = set()
    for path in pages:
        page = client.get(path)
        assert page.status_code == 200
        assert "<html" in page.text.lower()
        referenced_assets.update(re.findall(r'(?:src|href)="(/assets/[^"]+)"', page.text))

    assert len(referenced_assets) >= 10
    for asset_url in sorted(referenced_assets):
        asset_resp = client.get(asset_url)
        assert asset_resp.status_code == 200, f"Missing asset {asset_url}"
        assert len(asset_resp.content) > 0

    # Also verify all seeded menu item image URLs exist
    for item in client.get("/api/v1/menu").json():
        if item["image_url"]:
            img_resp = client.get(item["image_url"])
            assert img_resp.status_code == 200, f"Missing menu image {item['image_url']}"


def test_public_menu_excludes_unavailable_and_filters_correctly(client):
    categories_resp = client.get("/api/v1/menu/categories")
    assert categories_resp.status_code == 200
    categories = categories_resp.json()
    assert len(categories) == 6

    all_items = client.get("/api/v1/menu").json()
    names = {item["name"] for item in all_items}
    # Unavailable demo item must remain hidden on public menu
    assert "Seasonal Mango Hibiscus Cooler" not in names
    assert "House Velvety Flat White" in names

    featured = client.get("/api/v1/menu?featured=true").json()
    assert all(item["is_featured"] for item in featured)

    search = client.get("/api/v1/menu?search=Sourdough").json()
    assert len(search) >= 1
    assert any("Sourdough" in item["name"] for item in search)

    coffee_cat = next(c for c in categories if c["name"] == "Coffee")
    coffee_items = client.get(f"/api/v1/menu?category_id={coffee_cat['id']}").json()
    assert all(item["category_id"] == coffee_cat["id"] for item in coffee_items)


def test_reservation_submission_and_validation(client):
    future_date = (date.today() + timedelta(days=3)).isoformat()
    payload = {
        "customer_name": "Aarav Sharma",
        "phone": "9876543210",
        "email": "aarav@example.com",
        "reservation_date": future_date,
        "reservation_time": "19:30:00",
        "guest_count": 4,
        "special_request": "Window-side seating if available",
    }
    resp = client.post("/api/v1/reservations", json=payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["status"] == "pending"
    assert "will contact you to confirm" in data["message"]

    # Past date must be rejected
    past_payload = {**payload, "reservation_date": (date.today() - timedelta(days=1)).isoformat()}
    past_resp = client.post("/api/v1/reservations", json=past_payload)
    assert past_resp.status_code == 422

    # Invalid guest count must be rejected
    bad_guests = {**payload, "guest_count": 0}
    assert client.post("/api/v1/reservations", json=bad_guests).status_code == 422

    # Honeypot spam field must be rejected
    spam_payload = {**payload, "website": "http://spam.example.com"}
    assert client.post("/api/v1/reservations", json=spam_payload).status_code == 400


def test_contact_form_validation_and_rate_limiting(client):
    # Missing both email and phone should fail
    missing_contact = client.post(
        "/api/v1/contact",
        json={"name": "Test User", "message": "Hello there, testing validation!"},
    )
    assert missing_contact.status_code == 422

    valid_payload = {
        "name": "Neha Verma",
        "email": "neha@example.com",
        "message": "Do you have gluten-free bread options?",
    }
    ok_resp = client.post("/api/v1/contact", json=valid_payload)
    assert ok_resp.status_code == 201

    # Exhaust contact rate limit (configured to 6 in fixture; 2 requests already sent)
    for _ in range(4):
        assert client.post("/api/v1/contact", json=valid_payload).status_code == 201
    limited = client.post("/api/v1/contact", json=valid_payload)
    assert limited.status_code == 429


def test_path_traversal_and_directory_listing_blocked(client):
    # Query parameters must not override mapped HTML files
    for probe in [
        "/?target=../backend/app/core/config.py",
        "/menu?target=../backend/corner_cup_cafe.db",
        "/admin/login?target=../backend/app/core/config.py",
    ]:
        resp = client.get(probe)
        assert resp.status_code == 200
        assert "<!DOCTYPE html>" in resp.text
        assert "SECRET_KEY" not in resp.text
        assert "SQLite format" not in resp.text

    # Static directories must not return directory listings
    assert client.get("/assets/").status_code == 404
    assert client.get("/uploads/").status_code == 404

    # /admin and /admin/ must redirect to /admin/login rather than expose directory listing
    for admin_root in ["/admin", "/admin/"]:
        redir = client.get(admin_root, follow_redirects=False)
        assert redir.status_code in (303, 307)
        assert redir.headers["location"] == "/admin/login"

    # Unauthenticated /admin/dashboard must redirect to /admin/login with no-store headers
    dash = client.get("/admin/dashboard", follow_redirects=False)
    assert dash.status_code == 303
    assert dash.headers["location"] == "/admin/login"
    assert "no-store" in dash.headers.get("cache-control", "")


def test_cors_allows_localhost_8001_with_credentials(client):
    resp = client.options(
        "/api/v1/settings",
        headers={
            "Origin": "http://localhost:8001",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:8001"
    assert resp.headers.get("access-control-allow-credentials") == "true"

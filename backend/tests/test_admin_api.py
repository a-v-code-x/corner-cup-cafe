import io

from PIL import Image


def _login_admin(client):
    return client.post(
        "/api/v1/auth/login",
        json={"email": "admin@cornercup.demo", "password": "CornerCupDemo!2026"},
    )


def test_admin_endpoints_require_auth(client):
    protected = [
        ("GET", "/api/v1/admin/me"),
        ("GET", "/api/v1/admin/dashboard"),
        ("GET", "/api/v1/admin/reservations"),
        ("GET", "/api/v1/admin/messages"),
        ("GET", "/api/v1/admin/menu"),
        ("POST", "/api/v1/auth/logout"),
    ]
    for method, url in protected:
        resp = client.request(method, url)
        assert resp.status_code == 401


def test_admin_login_logout_and_invalid_credentials(client):
    session_before = client.get("/api/v1/auth/session")
    assert session_before.status_code == 200
    assert session_before.json()["authenticated"] is False

    bad = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@cornercup.demo", "password": "WrongPassword123"},
    )
    assert bad.status_code == 401

    ok = _login_admin(client)
    assert ok.status_code == 200
    assert ok.json()["email"] == "admin@cornercup.demo"
    captured_cookie = client.cookies.get("corner_cup_session")
    assert captured_cookie

    session_after = client.get("/api/v1/auth/session")
    assert session_after.status_code == 200
    assert session_after.json()["authenticated"] is True

    me = client.get("/api/v1/admin/me")
    assert me.status_code == 200

    # Authenticated dashboard HTML is served directly
    dash = client.get("/admin/dashboard", follow_redirects=False)
    assert dash.status_code == 200
    assert "no-store" in dash.headers.get("cache-control", "")

    logout = client.post("/api/v1/auth/logout")
    assert logout.status_code == 200

    after_logout = client.get("/api/v1/admin/me")
    assert after_logout.status_code == 401

    # Captured cookie must remain rejected server-side after logout
    client.cookies.set("corner_cup_session", captured_cookie)
    reused = client.get("/api/v1/admin/me")
    assert reused.status_code == 401


def test_admin_menu_category_reservation_and_settings_crud(client):
    assert _login_admin(client).status_code == 200

    # Create category and check duplicate/in-use protection
    cat_resp = client.post(
        "/api/v1/admin/categories",
        json={"name": "Seasonal Bakes", "display_order": 9, "is_active": True},
    )
    assert cat_resp.status_code == 201
    new_cat_id = cat_resp.json()["id"]

    # Create menu item in the new category
    item_resp = client.post(
        "/api/v1/admin/menu",
        json={
            "category_id": new_cat_id,
            "name": "Pistachio Brioche Bostock",
            "description": "Twice-baked brioche soaked in orange blossom syrup.",
            "price": 310,
            "is_vegetarian": True,
            "is_featured": True,
            "is_available": True,
            "display_order": 1,
        },
    )
    assert item_resp.status_code == 201
    item_id = item_resp.json()["id"]

    # Deleting category with items must fail with 409
    assert client.delete(f"/api/v1/admin/categories/{new_cat_id}").status_code == 409

    # Hide item -> should disappear from public menu
    assert client.patch(f"/api/v1/admin/menu/{item_id}", json={"is_available": False}).status_code == 200
    public_names = {i["name"] for i in client.get("/api/v1/menu").json()}
    assert "Pistachio Brioche Bostock" not in public_names

    # Delete item then delete now-empty category
    assert client.delete(f"/api/v1/admin/menu/{item_id}").status_code == 200
    assert client.delete(f"/api/v1/admin/categories/{new_cat_id}").status_code == 200

    # Update reservation status
    reservations = client.get("/api/v1/admin/reservations").json()
    pending_res = next(r for r in reservations if r["status"] == "pending")
    patch_res = client.patch(
        f"/api/v1/admin/reservations/{pending_res['id']}",
        json={"status": "confirmed"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "confirmed"

    # Toggle message read state
    messages = client.get("/api/v1/admin/messages").json()
    unread = next(m for m in messages if not m["is_read"])
    patch_msg = client.patch(f"/api/v1/admin/messages/{unread['id']}", json={"is_read": True})
    assert patch_msg.status_code == 200
    assert patch_msg.json()["is_read"] is True

    # Update white-label settings
    patch_settings = client.patch(
        "/api/v1/admin/settings",
        json={"business_name": "Banyan Leaf Roasters", "currency_symbol": "$"},
    )
    assert patch_settings.status_code == 200
    public_settings = client.get("/api/v1/settings").json()
    assert public_settings["business_name"] == "Banyan Leaf Roasters"
    assert public_settings["currency_symbol"] == "$"


def test_admin_image_upload_validation(client):
    assert _login_admin(client).status_code == 200

    # Valid PNG upload
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), color=(184, 80, 42)).save(buf, format="PNG")
    buf.seek(0)
    ok = client.post(
        "/api/v1/admin/upload-image",
        files={"file": ("latte.png", buf, "image/png")},
    )
    assert ok.status_code == 200
    assert ok.json()["image_url"].startswith("/uploads/")

    # Invalid non-image payload rejected
    bad = client.post(
        "/api/v1/admin/upload-image",
        files={"file": ("script.png", io.BytesIO(b"not-a-real-image"), "image/png")},
    )
    assert bad.status_code == 400

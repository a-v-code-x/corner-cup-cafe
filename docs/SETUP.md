# Local Development Setup

## 1. Create a Python Virtual Environment

```bash
cd restaurant-website/backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 2. Configure Environment Variables

```bash
cp .env.example .env
```

Review `.env` and adjust `SECRET_KEY`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD` as desired.
Default demo admin credentials in `.env.example`:
- **Email:** `admin@cornercup.demo`
- **Password:** `CornerCupDemo!2026`

## 3. Run the Application

```bash
uvicorn app.main:app --reload --port 8000
```

Open:
- Public Website: `http://127.0.0.1:8000/`
- Admin Login: `http://127.0.0.1:8000/admin/login`
- Interactive OpenAPI Docs: `http://127.0.0.1:8000/docs`

## 4. Run Automated Tests

```bash
pytest -v
```

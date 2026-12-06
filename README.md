# Restaurant & Café Website Platform

A reusable, full-stack restaurant and café website built with **HTML/CSS/JavaScript**, **FastAPI**, **SQLAlchemy**, and **SQLite** (PostgreSQL-ready for production).

The default seed launches a fictional demo showcase — **The Corner Cup Café** — so you can preview or pitch the platform right away, then customize the business name, tagline, theme colours, hours, WhatsApp link, menu categories, dishes, and photos directly from the Admin Dashboard.

## Key Features

- **Customer-Facing Website (`/`)**:
  - **Home (`/`)**: Editorial hero, café highlights, live featured menu items, story preview, gallery preview, sample demo reviews, opening hours, address, map link, and click-to-chat WhatsApp integration.
  - **Menu (`/menu`)**: Database-driven menu with category filters, keyword search, vegetarian filter, and automatic hiding of unavailable items.
  - **About (`/about`)**: Story & craft showcase.
  - **Gallery (`/gallery`)**: Filterable responsive gallery with accessible lightbox viewer.
  - **Reservations (`/reservation`)**: Validated reservation request form (rejects past dates and invalid guest counts) saving pending requests to the database.
  - **Contact (`/contact`)**: Business details, hours, map link, WhatsApp chat, and validated contact message form.
- **Private Owner Admin Portal (`/admin/login`, `/admin/dashboard`)**:
  - Argon2 password hashing + HMAC-signed HttpOnly session cookies.
  - Live summary KPIs (Menu Items, Pending Reservations, Confirmed Tables, Unread Messages).
  - Full Menu & Category management with safe image upload (`JPEG`/`PNG`/`WebP`) and instant visibility toggles.
  - Reservation status workflow (`pending` → `confirmed` / `rejected` / `completed`) with quick WhatsApp reply links.
  - Contact message inbox with Read/Unread toggles.
  - White-label Brand & Theme Customizer (business name, currency, hours, WhatsApp number, accent/background palette presets).

## visit site : https://corner-cup-cafe.onrender.com
## Quick Start

See [docs/SETUP.md](docs/SETUP.md) for local setup, [docs/API.md](docs/API.md) for API endpoints, and [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for production hosting.

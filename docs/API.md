# API Reference (`/api/v1`)

All endpoints return JSON. Admin routes require an authenticated `corner_cup_session` HttpOnly cookie set by `/api/v1/auth/login`.

## Public Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/health` | Service health check |
| `GET` | `/api/v1/settings` | Public business branding, hours, contact details, and theme colours |
| `GET` | `/api/v1/menu/categories` | Active categories ordered by `display_order` with available item counts |
| `GET` | `/api/v1/menu` | Available items in active categories (`category_id`, `featured`, `vegetarian`, `search`) |
| `GET` | `/api/v1/menu/{item_id}` | Single available menu item |
| `POST` | `/api/v1/reservations` | Submit a pending table reservation request |
| `POST` | `/api/v1/contact` | Submit a customer contact enquiry |

## Authentication Endpoints

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `POST` | `/api/v1/auth/login` | Public | Verify admin credentials and issue HttpOnly cookie |
| `POST` | `/api/v1/auth/logout` | Admin | Clear admin session cookie |

## Admin Endpoints (Protected)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/admin/me` | Current authenticated admin profile |
| `GET` | `/api/v1/admin/dashboard` | Summary counts for items, reservations, and unread messages |
| `GET` | `/api/v1/admin/categories` | List all categories (active & hidden) |
| `POST` | `/api/v1/admin/categories` | Create a category |
| `PATCH` | `/api/v1/admin/categories/{id}` | Edit category name, order, or visibility |
| `DELETE` | `/api/v1/admin/categories/{id}` | Delete an empty category |
| `GET` | `/api/v1/admin/menu` | List all menu items (available & hidden) |
| `POST` | `/api/v1/admin/menu` | Create a menu item |
| `PATCH` | `/api/v1/admin/menu/{id}` | Edit item details, price, or visibility |
| `DELETE` | `/api/v1/admin/menu/{id}` | Delete a menu item |
| `POST` | `/api/v1/admin/upload-image` | Upload a validated JPEG/PNG/WebP image |
| `GET` | `/api/v1/admin/reservations` | List reservations (optional `?status=pending`) |
| `PATCH` | `/api/v1/admin/reservations/{id}` | Update status (`pending`, `confirmed`, `rejected`, `completed`) |
| `GET` | `/api/v1/admin/messages` | List contact enquiries |
| `PATCH` | `/api/v1/admin/messages/{id}` | Toggle `is_read` |
| `PATCH` | `/api/v1/admin/settings` | Update business branding, hours, contact info, and theme palette |

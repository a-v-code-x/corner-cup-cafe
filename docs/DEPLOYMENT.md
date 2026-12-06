# Production Deployment Guide

## Checklist Before Going Live

1. **Secrets & Authentication**:
   - Set a strong random `SECRET_KEY` (at least 32 random bytes).
   - Set `ENVIRONMENT=production`, `DEMO_MODE=false`, and `COOKIE_SECURE=true` (requires HTTPS).
   - Change `ADMIN_EMAIL` and `ADMIN_PASSWORD` before seeding production, or rotate immediately.
2. **Database**:
   - Provision a managed PostgreSQL database and set `DATABASE_URL` accordingly (e.g., `postgresql+psycopg://...`).
   - Enable automated daily database backups and test restoration.
3. **Media & Uploads**:
   - Replace all demo artwork in `frontend/assets/images/` with owner-supplied, licensed photography.
   - Configure persistent volume storage or object storage (S3 / R2 / GCS) for `uploads/` so uploaded dish photos survive redeployments.
4. **Domain, HTTPS & CORS**:
   - Serve behind HTTPS with a valid TLS certificate.
   - Restrict `CORS_ORIGINS` strictly to your production domain (e.g., `https://thecornercup.example`).
5. **Client Content Sign-off**:
   - Confirm the business owner approves all published text, prices, opening hours, testimonials, privacy note, and WhatsApp number.
   - Turn off the demo ribbon in **Admin Dashboard → Site & Brand Settings**.

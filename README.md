# 📦 BizFlow Backend

*A Production-Grade Inventory, Sales & Reporting Backend (Django + PostgreSQL + Redis + Celery)*

BizFlow is a **modular, scalable backend system** built with Django.
It provides core business functionality for small & medium enterprises:

* Inventory management
* Customer management
* Sales processing (atomic, concurrency-safe)
* Invoice generation (Celery + Redis)
* JWT Authentication
* Reporting (daily, monthly, low-stock)
* Caching (Redis)
* Admin dashboard for full data control

The system is engineered using **enterprise backend standards**:
service layers, transactional consistency, cache invalidation, containerized infrastructure, and complete API endpoints.

---

## 🚀 Features

### 🔐 Authentication

* JWT-based stateless token authentication
* Django admin for staff & superuser management

### 📦 Products Module

* Create, update, delete products (staff-only)
* Stock management & reorder alerts
* SKU support & search filtering

### 👥 Customers Module

* CRUD operations
* Email/phone validation
* Staff-controlled updates

### 💰 Sales Module

* Atomic creation with `transaction.atomic()`
* Row-level locking with `select_for_update()`
* Idempotency via `client_reference`
* Stock deduction
* Invoice number generation

### 🧾 Invoice Generation

* Asynchronous generation via Celery worker
* HTML → PDF (WeasyPrint) or fallback text invoice
* Stored in `/media/invoices/`
* Linked in Sale detail

### 📊 Reporting Module

* Daily sales (+ top products)
* Monthly revenue summary
* Low-stock report
* Redis caching + invalidation

### 🗃 Database & Caching

* PostgreSQL (development or production)
* Redis for cache + Celery broker

### 🐳 Dockerized Environment

* `web` (Django)
* `db` (Postgres)
* `redis` (cache + broker)
* `celery` (worker)

---

# 🏗 System Architecture

```
          Clients (Mobile / Web / Postman)
                         │
                         ▼
                Django Backend (API)
                         │
                         ▼
               Service Layer Logic
                         │
  ┌───────────── Django ORM Models ─────────────┐
  │                                             │
  ▼                                             ▼
PostgreSQL (DB)                     Redis (Cache / Celery Broker)
                                               │
                                               ▼
                                     Celery Workers (Invoices)
```

---

# 📁 Project Structure

```
backend/
├── backend/               # Django project settings & config
├── core/                 # JWT auth, middlewares, validators
├── products/             # Product CRUD module
├── customers/            # Customer CRUD module
├── sales/                # Sales, sale items, service layer
├── reports/              # Daily/monthly/low-stock API views
├── templates/            # Invoice templates (HTML)
├── media/                # Generated invoices
├── docker/               # Entry point script
├── logs/                 # Application logs
├── docker-compose.yml
├── Dockerfile
└── README.md             # This file
```

---

# ⚙️ Tech Stack

| Component          | Technology                 |
| ------------------ | -------------------------- |
| **Framework**      | Django 4.x                 |
| **Database**       | PostgreSQL                 |
| **Auth**           | JWT (PyJWT)                |
| **Task Queue**     | Celery 5                   |
| **Broker / Cache** | Redis                      |
| **PDF Engine**     | WeasyPrint / fallback text |
| **ORM**            | Django ORM                 |
| **Containers**     | Docker / Compose           |
| **Logging**        | Django logging + log files |

---

# 🔑 API Authentication (JWT)

### Obtain a token

```
POST /auth/token/
Content-Type: application/json

{
  "username": "admin",
  "password": "password123"
}
```

### Response

```
{
  "access": "<jwt token>"
}
```

### Use token

```
Authorization: Bearer <token>
```

---

# 📘 Key API Endpoints

### Products

```
GET    /api/products/
POST   /api/products/create/        (staff only)
GET    /api/products/<id>/
PUT    /api/products/<id>/          (staff only)
DELETE /api/products/<id>/          (staff only)
```

### Customers

```
GET    /api/customers/
POST   /api/customers/create/       (staff only)
GET    /api/customers/<id>/
PUT    /api/customers/<id>/         (staff only)
DELETE /api/customers/<id>/         (staff only)
```

### Sales

```
POST   /api/sales/create/
GET    /api/sales/                  (staff)
GET    /api/sales/<id>/             (staff)
```

### Reports

```
GET /api/reports/daily/?date=YYYY-MM-DD
GET /api/reports/monthly/?month=YYYY-MM
GET /api/reports/low-stock/?threshold=N
```

---

# 🐳 Running with Docker

## 1. Create `.env`

```
DEBUG=1
SECRET_KEY=dev-secret
POSTGRES_DB=bizflow
POSTGRES_USER=bizflow_user
POSTGRES_PASSWORD=bizflowpass
POSTGRES_HOST=db
POSTGRES_PORT=5432

REDIS_URL=redis://redis:6379/0
JWT_SECRET=dev-jwt-secret
```

## 2. Build & Start

```
docker compose build
docker compose up -d
```

## 3. Run migrations

```
docker compose exec web python manage.py migrate
```

## 4. Create superuser

```
docker compose exec web python manage.py createsuperuser
```

---

# 🗄 Setup Without Docker (Local Only)

1. Install dependencies

   ```
   pip install -r requirements.txt
   ```

2. Install PostgreSQL and create DB

   ```
   CREATE DATABASE bizflow;
   CREATE USER bizflow_user WITH PASSWORD 'bizflowpass';
   GRANT ALL PRIVILEGES ON DATABASE bizflow TO bizflow_user;
   ```

3. Export environment variables

   ```bash
   export POSTGRES_DB=bizflow
   export POSTGRES_USER=bizflow_user
   export POSTGRES_PASSWORD=bizflowpass
   export POSTGRES_HOST=127.0.0.1
   export POSTGRES_PORT=5432
   ```

4. Apply migrations

   ```
   python manage.py migrate
   ```

5. Create superuser

   ```
   python manage.py createsuperuser
   ```

---

# 🧪 Testing

Run full test suite:

```
python manage.py test
```

Run tests inside Docker:

```
docker compose exec web python manage.py test
```

Tests cover:

* JWT authentication
* Product/customer CRUD
* Sales logic
* Idempotency
* Reports generation
* Cache invalidation

---

# 🧾 Logging

Logs are written to:

```
logs/application.log
```

Configured in `LOGGING` section of `settings.py`
Format example:

```
[2025-01-05 10:12:34] INFO sales.services: Created sale INV20250105-ab12
```

---

# 🧬 Concurrency & Reliability Highlights

* Uses `transaction.atomic()` for sale creation
* Row-level locking via `select_for_update()` to prevent overselling
* `client_reference` ensures idempotency
* Cache invalidation ensures fresh report data
* Background invoice task protected by retry logic

---

# 📄 Data Migration (SQLite → PostgreSQL)

If starting from SQLite:

```bash
python manage.py dumpdata > full.json
# switch to Postgres
python manage.py loaddata full.json
```


# SmartWarehouse API

Intelligent warehouse management system with real-time MQTT monitoring, multi-database support, and granular RBAC authorization.

Built as a portfolio project to demonstrate production-grade backend patterns: async FastAPI, state machines, JWT + RBAC, multi-database architecture, MQTT messaging, WebSocket real-time updates, and a full test suite (unit + integration + e2e).

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Framework** | FastAPI (fully async) |
| **ORM** | SQLModel (SQLAlchemy + Pydantic) |
| **Primary DB** | PostgreSQL 16 |
| **Legacy DB** | MariaDB 10.11 |
| **Migrations** | Alembic (async) |
| **Messaging** | MQTT via aiomqtt + Eclipse Mosquitto |
| **Auth** | JWT (python-jose) + bcrypt |
| **Access Control** | Custom RBAC with granular permissions |
| **State Machine** | transitions library |
| **Real-time** | WebSocket broadcast |
| **Package Manager** | uv |
| **Testing** | pytest + pytest-asyncio (131 tests) |
| **Containerization** | Docker + Docker Compose |
| **Frontend** | React 18 + TypeScript + Vite + Tailwind CSS |

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                  FastAPI Application                 │
│  ┌──────────┐  ┌──────────┐  ┌────────────────────┐ │
│  │  Routers │  │ Services │  │  MQTT Background   │ │
│  │  /auth   │  │  RBAC    │  │  Stock Alert Task  │ │
│  │  /items  │  │  Order   │  │  (every 60s)       │ │
│  │  /orders │  │  Stock   │  └────────────────────┘ │
│  │  /rbac   │  └──────────┘                         │
│  └──────────┘                                        │
└────────────┬──────────────────────────┬─────────────┘
             │                          │
    ┌────────▼────────┐      ┌──────────▼──────────┐
    │  PostgreSQL 16  │      │    MariaDB 10.11     │
    │  (primary DB)   │      │  (legacy inventory)  │
    │  users, orders  │      │  read-only bridge    │
    │  items, RBAC    │      └─────────────────────┘
    └─────────────────┘
             │
    ┌────────▼────────┐
    │   MQTT Broker   │
    │  (Mosquitto)    │
    │  warehouse/...  │
    └─────────────────┘
```

## RBAC Permissions

| Permission | Description |
|---|---|
| `items:read` | View items and categories |
| `items:write` | Create and update items |
| `items:delete` | Delete items |
| `orders:read` | View orders |
| `orders:write` | Create and update orders |
| `orders:confirm` | Confirm pending orders |
| `orders:ship` | Mark orders as shipped (decrements stock) |
| `orders:deliver` | Mark orders as delivered |
| `orders:cancel` | Cancel orders (restores stock if shipped) |
| `analytics:read` | View dashboard and reports |
| `suppliers:read/write` | Manage suppliers |
| `rbac:admin` | Manage roles and permissions |

**Roles**: `viewer` → `operator` → `manager` → `admin`

## Order State Machine

```
PENDING → CONFIRMED → PROCESSING → SHIPPED → DELIVERED
   ↘            ↘           ↘           ↘
                        CANCELLED
```

Cancelling a SHIPPED order automatically restores stock levels.

## Running Locally

```bash
# 1. Copy the configuration file
cp .env.example .env

# 2. Start all services
docker compose up --build

# The API will be available at http://localhost:8000
# Swagger UI: http://localhost:8000/docs
# Default admin: admin@smartwarehouse.dev / Admin1234!
```

## Running Tests

```bash
# All tests (requires Docker Compose running)
cd project && uv run pytest app/tests/ -v

# Unit tests only (fast, no DB required)
uv run pytest app/tests/unit/ -v

# Integration tests
uv run pytest app/tests/integration/ -v

# E2E tests
uv run pytest app/tests/e2e/ -v

# With coverage report
uv run pytest app/tests/ --cov=app --cov-report=html
```

## API Endpoints

```
GET  /health                           Health check
GET  /health/ready                     Readiness check (DB connectivity)
POST /auth/login                       Get JWT token
GET  /auth/me                          Current user info + permissions

GET  /items/                           List items (filters: low_stock, category_id)
POST /items/                           Create item
POST /items/{id}/barcode-scan          Register stock movement + MQTT event

POST /orders/                          Create order
POST /orders/{id}/confirm              PENDING → CONFIRMED
POST /orders/{id}/process              CONFIRMED → PROCESSING
POST /orders/{id}/ship                 PROCESSING → SHIPPED (decrements stock)
POST /orders/{id}/deliver              SHIPPED → DELIVERED
POST /orders/{id}/cancel               → CANCELLED (restores stock if shipped)

GET  /analytics/dashboard              Aggregate metrics
GET  /analytics/stock-levels           Items with low_stock flag
GET  /analytics/order-stats            Orders by status

GET  /inventory/legacy/                Query MariaDB legacy inventory

POST /rbac/users/{email}/roles/{role}  Assign role to user
GET  /rbac/permissions/                List all permissions
```

## MQTT Topics

| Topic | Trigger |
|---|---|
| `warehouse/barcode/scan` | Item barcode scanned |
| `warehouse/stock/alert` | Item below reorder threshold (every 60s) |
| `warehouse/order/confirmed` | Order confirmed |
| `warehouse/order/delivered` | Order delivered |
| `warehouse/order/status` | Any order status change |

## Database Migrations

```bash
# Apply all migrations
uv run alembic upgrade head

# Create a new migration
uv run alembic revision --autogenerate -m "description"

# Rollback one migration
uv run alembic downgrade -1
```

## Author

Yassir Sobhi

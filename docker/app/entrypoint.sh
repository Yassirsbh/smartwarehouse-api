#!/bin/sh
set -e

echo "Waiting for PostgreSQL..."
until pg_isready -h web-db -p 5432 -U smartwh; do
  sleep 0.5
done
echo "PostgreSQL ready."

. /usr/src/.venv/bin/activate

echo "Running Alembic migrations..."
alembic upgrade head
echo "Migrations complete."

echo "Seeding RBAC data..."
python -m app.init_rbac
echo "RBAC seed complete."

echo "Starting SmartWarehouse API..."
exec "$@"

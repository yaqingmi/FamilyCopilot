#!/usr/bin/env bash
set -euo pipefail

# Wait for the database, then apply migrations before starting the app.
echo "Running database migrations..."
for attempt in $(seq 1 10); do
  if alembic upgrade head; then
    echo "Migrations applied."
    break
  fi
  echo "Database not ready (attempt ${attempt}/10), retrying in 3s..."
  sleep 3
done

exec "$@"

#!/usr/bin/env bash
set -e

echo "Container entrypoint: waiting for Postgres..."

python - <<'PY'
import os, time, sys
try:
    import psycopg2
except Exception:
    print('psycopg2 not installed or not importable', file=sys.stderr)
    sys.exit(1)
host = os.environ.get('POSTGRES_HOST', '127.0.0.1')
port = int(os.environ.get('POSTGRES_PORT', '5432'))
user = os.environ.get('POSTGRES_USER', 'sysuser1')
db = os.environ.get('POSTGRES_DB', 'POSsystem')
pw = os.environ.get('POSTGRES_PASSWORD', 'Qwerty@2003')
for i in range(60):
    try:
        conn = psycopg2.connect(host=host, port=port, user=user, password=pw, dbname=db)
        conn.close()
        print('Postgres is available')
        sys.exit(0)
    except Exception as e:
        print('Postgres not ready, retrying...')
        time.sleep(1)
print('Timed out waiting for Postgres', file=sys.stderr)
sys.exit(1)
PY

echo "Running migrations..."
python manage.py migrate --noinput

echo "Collecting static files..."
python manage.py collectstatic --noinput

echo "Entrypoint: executing: $@"
exec "$@"

#!/usr/bin/env bash
# Render production build script for OPTIVA TECHNOLOGIES
set -o errexit

echo "==> Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

echo "==> Collecting static files (WhiteNoise)..."
python manage.py collectstatic --noinput

echo "==> Verifying Django deployment config..."
python manage.py check --deploy --fail-level ERROR

if [ "${RUN_MIGRATIONS_ON_BUILD:-false}" = "true" ]; then
  echo "==> Running database migrations..."
  python manage.py migrate --noinput
fi

echo "==> OPTIVA build completed successfully."

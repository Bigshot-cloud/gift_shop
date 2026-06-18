#!/usr/bin/env bash
set -e
cd "$(dirname "$0")/.."

echo "Installing dependencies..."
python -m pip install -r requirements.txt

echo "Applying database migrations..."
python manage.py migrate --noinput

echo "Collecting static assets..."
python manage.py collectstatic --noinput

echo "Starting Gunicorn using production settings..."
gunicorn --config gunicorn.conf.py config.wsgi:application

#!/bin/sh
set -e
mkdir -p "$DATA_DIR/media"
python manage.py migrate --noinput
exec "$@"

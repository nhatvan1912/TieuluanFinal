#!/bin/bash
set -e

echo "Waiting for database..."
python -c "
import time, os
import pymysql
host = os.getenv('DB_HOST', 'mysql')
port = int(os.getenv('DB_PORT', 3306))
user = os.getenv('DB_USER', 'root')
password = os.getenv('DB_PASSWORD', 'root')
for i in range(30):
    try:
        conn = pymysql.connect(host=host, port=port, user=user, password=password)
        conn.close()
        print('Database is ready!')
        break
    except Exception:
        print(f'Waiting for database... ({i+1}/30)')
        time.sleep(2)
"

echo "Running migrations..."
python manage.py makemigrations
python manage.py migrate --noinput --fake-initial

echo "Seeding default vouchers..."
python manage.py seed_vouchers

echo "Starting server..."
exec python manage.py runserver 0.0.0.0:${PORT:-8000}

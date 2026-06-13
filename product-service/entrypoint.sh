#!/bin/bash
set -e

echo "Waiting for database..."
python -c "
import time, os, psycopg2
host = os.getenv('DB_HOST', 'postgres')
port = int(os.getenv('DB_PORT', 5432))
user = os.getenv('DB_USER', 'postgres')
password = os.getenv('DB_PASSWORD', 'postgrespassword')
dbname = os.getenv('DB_NAME', 'product_db')
for i in range(30):
    try:
        conn = psycopg2.connect(host=host, port=port, user=user, password=password, dbname=dbname)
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

echo "Starting server..."
exec python manage.py runserver 0.0.0.0:${PORT:-8002}

import psycopg2
import os
from dotenv import load_dotenv

load_dotenv()

try:
    conn = psycopg2.connect(
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=os.getenv("DB_PORT", "5432"),
    )
    print("✅ Подключение успешно! PostgreSQL жив и отвечает.")
    conn.close()
except Exception as e:
    print("❌ Ошибка подключения к базе данных:")
    print(e)

import psycopg2
from faker import Faker

fake = Faker('uk_UA')

DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "postgres"
DB_USER = "postgres"
DB_PASS = "*******"

try:
    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASS
    )
    conn.autocommit = True
    cursor = conn.cursor()
    print("PostgreSQL підключено\n")

    cursor.execute("DROP TABLE IF EXISTS lab0_users;")
    cursor.execute("""
        CREATE TABLE lab0_users (
            id SERIAL PRIMARY KEY,
            name VARCHAR(100),
            email VARCHAR(100),
            city VARCHAR(100)
        );
    """)
    print("Таблицю 'lab0_users' створено.")
    for _ in range(10):
        name = fake.name()
        email = fake.ascii_email()
        city = fake.city()
        cursor.execute(
            "INSERT INTO lab0_users (name, email, city) VALUES (%s, %s, %s)",
            (name, email, city)
        )

    print("\n--- Дані після вставки ---")
    cursor.execute("SELECT * FROM lab0_users LIMIT 5;")
    for row in cursor.fetchall():
        print(row)

    cursor.execute("UPDATE lab0_users SET city = 'Київ' WHERE id = 1;")
    print("\n--- Дані після оновлення ---")
    cursor.execute("SELECT * FROM lab0_users WHERE id = 1;")
    print(cursor.fetchone())

    cursor.execute("DELETE FROM lab0_users WHERE id = 2;")
    print("\n--- Запис з id=2 видалено ---")
    cursor.execute("SELECT * FROM lab0_users WHERE id = 2;")
    print(cursor.fetchone())

except Exception as e:
    print(f"Помилка при роботі з базою даних: {e}")
finally:
    if 'conn' in locals() and conn:
        cursor.close()
        conn.close()
        print("\nПідключення до бази закрито.")
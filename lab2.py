import psycopg2
from psycopg2.extras import execute_values
import time
from faker import Faker
import random
from datetime import date, timedelta

fake = Faker('uk_UA')

DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "oid_lab2"
DB_USER = "postgres"
DB_PASS = "******"


def create_schemas(cursor):
    print("1. Створення схеми 'Зірка'")
    cursor.execute("""
        DROP TABLE IF EXISTS star_sales, star_products, star_customers CASCADE;

        CREATE TABLE star_customers (
            id SERIAL PRIMARY KEY,
            name VARCHAR(100),
            city VARCHAR(100)
        );
        CREATE TABLE star_products (
            id SERIAL PRIMARY KEY,
            name VARCHAR(100),
            category VARCHAR(100),
            price DECIMAL(10, 2)
        );
        CREATE TABLE star_sales (
            id SERIAL PRIMARY KEY,
            customer_id INT REFERENCES star_customers(id),
            product_id INT REFERENCES star_products(id),
            quantity INT,
            total_amount DECIMAL(10, 2),
            sale_date DATE
        );
    """)

    print("2. Створення схеми 'Сніжинка'")
    cursor.execute("""
        DROP TABLE IF EXISTS snow_sales, snow_products, snow_categories, snow_customers, snow_cities CASCADE;

        CREATE TABLE snow_cities (
            id SERIAL PRIMARY KEY,
            city_name VARCHAR(100)
        );
        CREATE TABLE snow_customers (
            id SERIAL PRIMARY KEY,
            name VARCHAR(100),
            city_id INT REFERENCES snow_cities(id)
        );
        CREATE TABLE snow_categories (
            id SERIAL PRIMARY KEY,
            category_name VARCHAR(100)
        );
        CREATE TABLE snow_products (
            id SERIAL PRIMARY KEY,
            name VARCHAR(100),
            category_id INT REFERENCES snow_categories(id),
            price DECIMAL(10, 2)
        );
        CREATE TABLE snow_sales (
            id SERIAL PRIMARY KEY,
            customer_id INT REFERENCES snow_customers(id),
            product_id INT REFERENCES snow_products(id),
            quantity INT,
            total_amount DECIMAL(10, 2),
            sale_date DATE
        );
    """)


def insert_data(cursor):
    print("3. Генерація та завантаження даних (1 000 000 записів)")
    categories = ['Електроніка', 'Одяг', 'Книги', 'Дім', 'Спорт', 'Іграшки', 'Краса', 'Авто', 'Меблі', 'Сад']
    cities = [fake.city() for _ in range(200)]

    for cat in categories:
        cursor.execute("INSERT INTO snow_categories (category_name) VALUES (%s)", (cat,))
    for city in cities:
        cursor.execute("INSERT INTO snow_cities (city_name) VALUES (%s)", (city,))

    product_prices = {}
    star_prods = []
    snow_prods = []
    for i in range(1, 1001):
        cat_id = random.randint(1, len(categories))
        price = round(random.uniform(50.0, 10000.0), 2)
        product_prices[i] = price

        star_prods.append((f"Продукт {i}", categories[cat_id - 1], price))
        snow_prods.append((f"Продукт {i}", cat_id, price))

    execute_values(cursor, "INSERT INTO star_products (name, category, price) VALUES %s", star_prods)
    execute_values(cursor, "INSERT INTO snow_products (name, category_id, price) VALUES %s", snow_prods)

    star_custs = []
    snow_custs = []
    for i in range(1, 10001):
        name = fake.name()
        city_id = random.randint(1, len(cities))

        star_custs.append((name, cities[city_id - 1]))
        snow_custs.append((name, city_id))

    execute_values(cursor, "INSERT INTO star_customers (name, city) VALUES %s", star_custs)
    execute_values(cursor, "INSERT INTO snow_customers (name, city_id) VALUES %s", snow_custs)

    start_date = date(2023, 1, 1)
    end_date = date(2023, 12, 31)
    days_between = (end_date - start_date).days

    for batch in range(5):
        star_sales_data = []
        snow_sales_data = []

        for _ in range(200000):
            cust_id = random.randint(1, 10000)
            prod_id = random.randint(1, 1000)
            qty = random.randint(1, 5)
            price = product_prices[prod_id]
            total = price * qty

            random_date = start_date + timedelta(days=random.randint(0, days_between))

            star_sales_data.append((cust_id, prod_id, qty, total, random_date))
            snow_sales_data.append((cust_id, prod_id, qty, total, random_date))

        execute_values(
            cursor,
            "INSERT INTO star_sales (customer_id, product_id, quantity, total_amount, sale_date) VALUES %s",
            star_sales_data,
            page_size=10000
        )
        execute_values(
            cursor,
            "INSERT INTO snow_sales (customer_id, product_id, quantity, total_amount, sale_date) VALUES %s",
            snow_sales_data,
            page_size=10000
        )
        print(f"   Завантажено {(batch + 1) * 200000} продажів...")


def test_performance(cursor):
    print("\n--- ТЕСТУВАННЯ ПРОДУКТИВНОСТІ ---")

    print("\nЗапит 1: Сумарні продажі по категоріях товарів")

    start_star_1 = time.time()
    cursor.execute("""
        SELECT p.category, SUM(s.total_amount) 
        FROM star_sales s
        JOIN star_products p ON s.product_id = p.id
        GROUP BY p.category;
    """)
    cursor.fetchall()
    end_star_1 = time.time()
    print(f"Час виконання (Схема 'Зірка'): {end_star_1 - start_star_1:.5f} секунд")

    start_snow_1 = time.time()
    cursor.execute("""
        SELECT c.category_name, SUM(s.total_amount) 
        FROM snow_sales s
        JOIN snow_products p ON s.product_id = p.id
        JOIN snow_categories c ON p.category_id = c.id
        GROUP BY c.category_name;
    """)
    cursor.fetchall()
    end_snow_1 = time.time()
    print(f"Час виконання (Схема 'Сніжинка'): {end_snow_1 - start_snow_1:.5f} секунд")

    print("\nЗапит 2: Топ-5 міст за сумарними продажами влітку")

    start_star_2 = time.time()
    cursor.execute("""
        SELECT c.city, SUM(s.total_amount) as total
        FROM star_sales s
        JOIN star_customers c ON s.customer_id = c.id
        WHERE s.sale_date >= '2023-06-01' AND s.sale_date <= '2023-08-31'
        GROUP BY c.city
        ORDER BY total DESC
        LIMIT 5;
    """)
    cursor.fetchall()

    end_star_2 = time.time()
    print(f"Час виконання (Схема 'Зірка'): {end_star_2 - start_star_2:.5f} секунд")

    start_snow_2 = time.time()
    cursor.execute("""
        SELECT city.city_name, SUM(s.total_amount) as total
        FROM snow_sales s
        JOIN snow_customers c ON s.customer_id = c.id
        JOIN snow_cities city ON c.city_id = city.id
        WHERE s.sale_date >= '2023-06-01' AND s.sale_date <= '2023-08-31'
        GROUP BY city.city_name
        ORDER BY total DESC
        LIMIT 5;
    """)
    cursor.fetchall()
    end_snow_2 = time.time()
    print(f"Час виконання (Схема 'Сніжинка'): {end_snow_2 - start_snow_2:.5f} секунд")

    print("\nЗапит 3: Детальна аналітика — місяць, категорія, місто та середній чек")

    start_star_3 = time.time()
    cursor.execute("""
            SELECT 
                EXTRACT(MONTH FROM s.sale_date) as month_num,
                p.category, 
                c.city, 
                COUNT(s.id) as total_orders,
                AVG(s.total_amount) as avg_check,
                SUM(s.total_amount) as total_sum
            FROM star_sales s
            JOIN star_products p ON s.product_id = p.id
            JOIN star_customers c ON s.customer_id = c.id
            GROUP BY month_num, p.category, c.city
            ORDER BY total_sum DESC
            LIMIT 10;
        """)
    cursor.fetchall()
    end_star_3 = time.time()
    print(f"Час виконання (Схема 'Зірка'): {end_star_3 - start_star_3:.5f} секунд")

    start_snow_3 = time.time()
    cursor.execute("""
            SELECT 
                EXTRACT(MONTH FROM s.sale_date) as month_num,
                cat.category_name, 
                ci.city_name, 
                COUNT(s.id) as total_orders,
                AVG(s.total_amount) as avg_check,
                SUM(s.total_amount) as total_sum
            FROM snow_sales s
            JOIN snow_products p ON s.product_id = p.id
            JOIN snow_categories cat ON p.category_id = cat.id
            JOIN snow_customers c ON s.customer_id = c.id
            JOIN snow_cities ci ON c.city_id = ci.id
            GROUP BY month_num, cat.category_name, ci.city_name
            ORDER BY total_sum DESC
            LIMIT 10;
        """)
    cursor.fetchall()
    end_snow_3 = time.time()
    print(f"Час виконання (Схема 'Сніжинка'): {end_snow_3 - start_snow_3:.5f} секунд")


if __name__ == "__main__":
    try:
        conn = psycopg2.connect(host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASS)
        conn.autocommit = True
        cursor = conn.cursor()
        #create_schemas(cursor)
        #insert_data(cursor)
        test_performance(cursor)

    except Exception as e:
        print(f"Помилка: {e}")
    finally:
        if 'conn' in locals() and conn:
            cursor.close()
            conn.close()
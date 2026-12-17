import psycopg2
import random
import json
import uuid
from datetime import datetime, timedelta

DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "oid_lab3"
DB_USER = "postgres"
DB_PASS = "******"


def setup_database(cursor):
    cursor.execute("""
        DROP TABLE IF EXISTS sensor_readings, sensor_errors;

        CREATE TABLE sensor_readings (
            id SERIAL PRIMARY KEY,
            event_id VARCHAR(50) UNIQUE NOT NULL,
            sensor_id VARCHAR(50) NOT NULL,
            temperature DECIMAL(5, 2) NOT NULL,
            humidity DECIMAL(5, 2) NOT NULL,
            recorded_at TIMESTAMP NOT NULL
        );

        CREATE TABLE sensor_errors (
            id SERIAL PRIMARY KEY,
            raw_data TEXT NOT NULL,
            error_reason VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

def generate_sensor_stream(count=100):
    sensors = ["TEMP_01", "TEMP_02", "TEMP_03", "TEMP_04"]
    valid_history = []

    for _ in range(count):
        chance = random.random()

        if chance < 0.15 and valid_history:
            yield random.choice(valid_history)
            continue

        record = {
            "event_id": str(uuid.uuid4())[:12],
            "sensor_id": random.choice(sensors),
            "temperature": round(random.uniform(15.0, 35.0), 2),
            "humidity": round(random.uniform(30.0, 70.0), 2),
            "recorded_at": (datetime.now() - timedelta(seconds=random.randint(0, 3600))).isoformat()
        }

        if 0.15 <= chance < 0.40:
            error_type = random.choice(["out_of_range_temp", "out_of_range_hum", "bad_type", "missing_field", "bad_date"])
            if error_type == "out_of_range_temp":
                record["temperature"] = random.choice([-150.0, 250.5])
            elif error_type == "out_of_range_hum":
                record["humidity"] = random.choice([-10.0, 145.0])
            elif error_type == "bad_type":
                record["temperature"] = "ERROR_NaN"
            elif error_type == "missing_field":
                record["sensor_id"] = None
            elif error_type == "bad_date":
                record["recorded_at"] = "2026-99-99 25:61:00"
        else:
            valid_history.append(record.copy())

        yield record


def validate_record(record):
    required_fields = ["event_id", "sensor_id", "temperature", "humidity", "recorded_at"]
    for field in required_fields:
        if record.get(field) is None or record.get(field) == "":
            return False, f"Відсутнє обов'язкове поле: {field}"

    try:
        temp = float(record["temperature"])
        hum = float(record["humidity"])
    except (ValueError, TypeError):
        return False, "Некоректний числовий тип для температури або вологості"

    if not (-50.0 <= temp <= 100.0):
        return False, f"Температура за межами норми (-50..100): {temp}"

    if not (0.0 <= hum <= 100.0):
        return False, f"Вологість за межами норми (0..100): {hum}"

    try:
        datetime.fromisoformat(record["recorded_at"])
    except (ValueError, TypeError):
        return False, f"Некоректний формат дати/часу: {record['recorded_at']}"

    return True, None


def run_pipeline(cursor, data_stream):
    stats = {
        "total": 0,
        "saved": 0,
        "duplicates_skipped": 0,
        "quarantined": 0
    }

    for record in data_stream:
        stats["total"] += 1
        try:
            is_valid, error_reason = validate_record(record)

            if not is_valid:
                cursor.execute(
                    "INSERT INTO sensor_errors (raw_data, error_reason) VALUES (%s, %s)",
                    (json.dumps(record, ensure_ascii=False), error_reason)
                )
                stats["quarantined"] += 1
                continue

            cursor.execute("""
                INSERT INTO sensor_readings (event_id, sensor_id, temperature, humidity, recorded_at)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (event_id) DO NOTHING;
            """, (
                record["event_id"],
                record["sensor_id"],
                float(record["temperature"]),
                float(record["humidity"]),
                record["recorded_at"]
            ))

            if cursor.rowcount == 1:
                stats["saved"] += 1
            else:
                stats["duplicates_skipped"] += 1

        except Exception as e:
            cursor.execute(
                "INSERT INTO sensor_errors (raw_data, error_reason) VALUES (%s, %s)",
                (str(record), f"Критичний збій обробки: {e}")
            )
            stats["quarantined"] += 1

    return stats


if __name__ == "__main__":
    try:
        conn = psycopg2.connect(
            host=DB_HOST, port=DB_PORT, dbname=DB_NAME, user=DB_USER, password=DB_PASS
        )
        conn.autocommit = True
        cursor = conn.cursor()

        setup_database(cursor)

        stream = list(generate_sensor_stream(100))

        print("--- ЗАПУСК 1: Первинна обробка потоку ---")
        stats_1 = run_pipeline(cursor, stream)
        print(f"Отримано записів:      {stats_1['total']}")
        print(f"Збережено в БД:        {stats_1['saved']}")
        print(f"Пропущено дублікатів:  {stats_1['duplicates_skipped']}")
        print(f"Відправлено в карантин:{stats_1['quarantined']}")

        print("\n--- ЗАПУСК 2: Тест ідемпотентності (повторна доставка тих самих 100 подій) ---")
        stats_2 = run_pipeline(cursor, stream)
        print(f"Отримано записів:      {stats_2['total']}")
        print(f"Збережено нових у БД:  {stats_2['saved']}")
        print(f"Пропущено дублікатів:  {stats_2['duplicates_skipped']}")
        print(f"Відправлено в карантин:{stats_2['quarantined']}")

    except Exception as e:
        print(f"Помилка підключення до БД: {e}")
    finally:
        if 'conn' in locals() and conn:
            cursor.close()
            conn.close()
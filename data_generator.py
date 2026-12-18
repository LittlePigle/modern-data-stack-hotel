# ============================================================
#  Генератор OLTP-даних: мережа готелів (варіант 28)
#  Дисципліна: Технології сховищ даних, ЛР №1
#  5 таблиць: hotels, rooms, guests (виміри)
#             reservations, room_services_ordered (факти)
# ============================================================

import os
import random
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
from faker import Faker

fake = Faker("uk_UA")
Faker.seed(42)
random.seed(42)
np.random.seed(42)

DATA_LAKE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data_lake")
DB_URL = os.environ.get(
    "DB_URL", "postgresql://admin:adminpassword@localhost:5432/hotel_dwh"
)

CITIES = [
    "Львів",
    "Київ",
    "Одеса",
    "Харків",
    "Дніпро",
    "Ужгород",
    "Івано-Франківськ",
    "Трускавець",
]
HOTEL_BRANDS = ["Grand", "Riverside", "Carpathian", "Sunrise", "Old Town"]
ROOM_TYPES = {
    "Standard": (1, 2, 1400.0),
    "Superior": (2, 2, 2100.0),
    "Deluxe": (2, 3, 3200.0),
    "Family": (3, 4, 3900.0),
    "Suite": (2, 4, 5600.0),
}
LOUNGE_SERVICES = [
    ("Сніданок у номер", 320.0),
    ("Вечеря у номер", 640.0),
    ("Прання та прасування", 250.0),
    ("Трансфер з аеропорту", 900.0),
    ("SPA-сеанс", 1500.0),
    ("Міні-бар", 180.0),
    ("Пізній check-out", 400.0),
    ("Оренда велосипеда", 300.0),
]


# ------------------------------------------------------------
# 1. ВИМІРИ
# ------------------------------------------------------------
def generate_hotels():
    """Вимір: готелі мережі."""
    data = []
    for i in range(1, 9):
        city = CITIES[i - 1]
        data.append(
            {
                "hotel_id": i,
                "hotel_name": f"{HOTEL_BRANDS[i % len(HOTEL_BRANDS)]} {city}",
                "city": city,
                "star_rating": random.choice([3, 4, 4, 5]),
                "opened_date": fake.date_between(start_date="-12y", end_date="-1y"),
            }
        )
    return pd.DataFrame(data)


def generate_rooms(n_per_hotel, hotel_ids):
    """Вимір: номери. Навмисно псуємо ~3% цін (<= 0) — для очистки в dbt."""
    data = []
    room_id = 1
    for hotel_id in hotel_ids:
        for rn in range(1, n_per_hotel + 1):
            room_type = random.choice(list(ROOM_TYPES.keys()))
            capacity, max_guests, base = ROOM_TYPES[room_type]
            price = round(base * random.uniform(0.85, 1.35), 2)
            if random.random() < 0.03:  # «брудні» дані: від'ємна або нульова ціна
                price = random.choice([-price, 0.0])
            data.append(
                {
                    "room_id": room_id,
                    "hotel_id": hotel_id,
                    "room_number": f"{rn // 10 + 1}{rn % 10:02d}",
                    "room_type": room_type,
                    "capacity": capacity,
                    "base_price": price,
                    "is_active": random.choice([True, True, True, False]),
                }
            )
            room_id += 1
    return pd.DataFrame(data)


def generate_guests(n):
    """Вимір: гості. 10% без email, 5% повних дублікатів."""
    data = []
    for i in range(1, n + 1):
        email = fake.email() if random.random() > 0.10 else None
        data.append(
            {
                "guest_id": i,
                "full_name": fake.name(),
                "email": email,
                "phone": fake.phone_number(),
                "country": random.choices(
                    ["Україна", "Польща", "Німеччина", "США"], weights=[80, 10, 6, 4]
                )[0],
                "city": fake.city(),
                "loyalty_tier": random.choices(
                    [None, "Silver", "Gold", "Platinum"], weights=[55, 25, 15, 5]
                )[0],
                "registration_date": fake.date_between(start_date="-3y", end_date="today"),
            }
        )
    df = pd.DataFrame(data)
    duplicates = df.sample(frac=0.05)
    return pd.concat([df, duplicates], ignore_index=True)


# ------------------------------------------------------------
# 2. ФАКТИ
# ------------------------------------------------------------
def generate_reservations(n, guest_ids, rooms_df):
    """Факт: бронювання."""
    room_rows = rooms_df[["room_id", "hotel_id", "capacity", "base_price"]].to_dict("records")
    data = []
    for _ in range(n):
        room = random.choice(room_rows)
        check_in = fake.date_between_dates(
            date_start=datetime.now().date() - timedelta(days=365),
            date_end=datetime.now().date(),
        )
        nights = random.randint(1, 14)
        status = random.choices(
            ["completed", "pending", "cancelled"], weights=[78, 12, 10]
        )[0]
        rate = abs(room["base_price"]) * random.choice([1.0, 1.0, 1.1, 1.25])
        data.append(
            {
                "reservation_id": fake.uuid4(),
                "guest_id": random.choice(guest_ids),
                "room_id": room["room_id"],
                "hotel_id": room["hotel_id"],
                "check_in_date": check_in,
                "check_out_date": check_in + timedelta(days=nights),
                "nights": nights,
                "adults": random.randint(1, 2),
                "children": random.choices([0, 0, 0, 1, 2], weights=[55, 20, 10, 10, 5])[0],
                "rate_per_night": round(rate, 2),
                "status": status,
                "created_at": fake.date_time_between(start_date="-1y", end_date="now"),
            }
        )
    return pd.DataFrame(data)


def generate_room_services(n, reservations_df):
    """Факт: замовлення послуг у номер (міні-бар, SPA, трансфер тощо)."""
    res_rows = reservations_df[
        ["reservation_id", "guest_id", "room_id", "check_in_date", "check_out_date", "status"]
    ].to_dict("records")
    service_reasons = random.choices(res_rows, weights=None, k=n)
    data = []
    for res in service_reasons:
        service_name, price = random.choice(LOUNGE_SERVICES)
        unit_price = round(price * random.uniform(0.9, 1.2), 2)
        if random.random() < 0.04:  # «брудні» дані: відсутня ціна
            unit_price = None
        days = (res["check_out_date"] - res["check_in_date"]).days or 1
        ordered_at = datetime.combine(
            res["check_in_date"], datetime.min.time()
        ) + timedelta(days=random.randint(0, max(days - 1, 0)), hours=random.randint(7, 23))
        data.append(
            {
                "order_id": fake.uuid4(),
                "reservation_id": res["reservation_id"],
                "guest_id": res["guest_id"],
                "room_id": res["room_id"],
                "service_name": service_name,
                "quantity": random.randint(1, 4),
                "unit_price": unit_price,
                "ordered_at": ordered_at,
            }
        )
    return pd.DataFrame(data)


# ------------------------------------------------------------
# 3. ОРКЕСТРАЦІЯ
# ------------------------------------------------------------
def generate_all():
    print("Генерація готелів...")
    df_hotels = generate_hotels()
    df_rooms = generate_rooms(40, df_hotels["hotel_id"].tolist())
    df_guests = generate_guests(1200)
    unique_guest_ids = df_guests["guest_id"].dropna().unique().tolist()
    print("Генерація бронювань...")
    df_reservations = generate_reservations(8000, unique_guest_ids, df_rooms)
    print("Генерація замовлень послуг у номер...")
    df_room_services = generate_room_services(3000, df_reservations)

    return {
        "hotels": df_hotels,
        "rooms": df_rooms,
        "guests": df_guests,
        "reservations": df_reservations,
        "room_services_ordered": df_room_services,
    }


def save_to_data_lake(tables):
    os.makedirs(DATA_LAKE, exist_ok=True)
    for name, df in tables.items():
        path = os.path.join(DATA_LAKE, f"raw_{name}.parquet")
        df.to_parquet(path, index=False)
        print(f"  {path}  ({len(df)} рядків)")


def load_data_to_dwh(tables=None):
    """Завантаження у схему raw (Full Load, ідемпотентно).

    Таблиця не дропається (на ній висять dbt-в'юхи staging), а очищається
    через TRUNCATE + INSERT — скрипт можна безпечно перезапускати.
    """
    from sqlalchemy import create_engine, text

    if tables is None:
        tables = generate_all()  # якщо викликається з Airflow

    engine = create_engine(DB_URL)
    with engine.begin() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS raw;"))

    for name, df in tables.items():
        with engine.begin() as conn:
            exists = conn.execute(
                text("select to_regclass(:t)"), {"t": f"raw.{name}"}
            ).scalar()
            if exists:
                conn.execute(text(f'TRUNCATE TABLE raw."{name}"'))
        print(f"Завантаження {name} -> raw.{name} ({len(df)} рядків)")
        df.to_sql(
            name, engine, schema="raw", if_exists="append", index=False, chunksize=1000
        )


    with engine.begin() as conn:
        counts = conn.execute(
            text(
                "select table_name, (xpath('/row/c/text()', "
                "query_to_xml(format('select count(*) as c from raw.%I', table_name), "
                "false, true, '')))[1]::text::int as rows "
                "from information_schema.tables where table_schema = 'raw' order by 1"
            )
        ).fetchall()
    for name, rows in counts:
        print(f"  raw.{name}: {rows}")
    print("Дані успішно завантажені у схему 'raw'!")


if __name__ == "__main__":
    tables = generate_all()
    print("\nЗбереження у Data Lake (Parquet)...")
    save_to_data_lake(tables)
    print("\nЗавантаження у DWH (PostgreSQL)...")
    load_data_to_dwh(tables)
    print("\nГотово.")

# Modern Data Stack — мережа готелів (варіант 28)

Наскрізний проєкт з дисципліни **«Технології сховищ даних»**: повний ELT-конвеєр
від генерації OLTP-даних до BI-дашборду.

**Стек:** Python 3.12 · PostgreSQL 15 (Docker) · dbt Core 1.12 · Apache Airflow 2.10 · Metabase

```
┌───────────────┐   ┌──────────────────────────┐   ┌───────────────┐   ┌──────────┐
│data_generator │ → │  raw (PostgreSQL, Docker)│ → │ dbt: staging  │ → │ Metabase │
│ Faker, pandas │   │  hotels / rooms / guests │   │ + marts       │   │   (BI)   │
└───────────────┘   │  reservations / services │   └───────────────┘   └──────────┘
        ▲           └──────────────────────────┘           ▲
        └────────── Apache Airflow: hotel_elt_pipeline ────┘
                    extract → dbt run → dbt test
```

## Предметна область

Мережа з 8 готелів в Україні: номери, гості, бронювання та послуги в номер.

| Шар | Таблиця | Тип | Рядків | Опис |
|---|---|---|---|---|
| raw | `hotels` | вимір | 8 | готелі мережі |
| raw | `rooms` | вимір | 320 | номерний фонд |
| raw | `guests` | вимір | 1260 | гості (1200 унікальних + 5% дублів) |
| raw | `reservations` | факт | 8000 | бронювання номерів |
| raw | `room_services_ordered` | факт | 3000 | замовлення послуг у номер |

Навмисно «брудні» дані, які очищаються в dbt: 10% `NULL` email, 5% дублікатів
`guest_id`, ~3% від'ємних цін номерів, 4% `NULL` цін послуг.

## Моделі dbt (схема «Зірка»)

```
sources (raw)
  hotels ───────► stg_hotels ─────────────► dim_hotels
  rooms ────────► stg_rooms ──────────────► dim_rooms
  guests ───────► stg_guests ─────────────► dim_guests
  reservations ─► stg_reservations ───────► fct_reservations (total_amount)
  room_services ► stg_room_services ──────► fct_room_services (revenue)
```

- **staging** (view): перейменування, кастинг типів, `coalesce` для NULL,
  дедуплікація `row_number()`, чистка від'ємних цін.
- **marts** (table): 3 виміри + 2 факти; `total_amount = nights * rate_per_night`,
  `revenue = quantity * unit_price`.
- **24 тести** dbt: `unique`, `not_null`, `relationships`.

## Оркестрація

`airflow/dags/hotel_pipeline.py` — DAG `hotel_elt_pipeline`, `schedule_interval='@daily'`,
`catchup=False`:

```
extract_and_load_raw_data  >>  dbt_run_transformations  >>  dbt_test_transformations
   (PythonOperator, ЛР №1)        (BashOperator: dbt run)      (BashOperator: dbt test)
```

## Структура репозиторію

```
.
├── docker-compose.yml        # PostgreSQL 15 + Metabase
├── data_generator.py         # генерація OLTP-даних + ідемпотентне завантаження в raw
├── requirements.txt          # залежності (venv)
├── hotel_dbt/                # dbt-проєкт
│   ├── dbt_project.yml
│   ├── profiles.yml.example  # шаблон доступів до DWH
│   └── models/
│       ├── staging/          # очищення, кастинг, дедуплікація + schema.yml
│       └── marts/            # «Зірка»: dim_*, fct_* + schema.yml
├── airflow/dags/
│   ├── hotel_pipeline.py     # DAG: extract → dbt run → dbt test
│   └── scripts/              # копія data_generator.py для DAG
└── images/                   # скріншоти для звітів і README
```

## Швидкий старт

```bash
docker compose up -d                      # PostgreSQL 15 + Metabase

python3.12 -m venv venv && source venv/bin/activate
pip install -r requirements.txt           # pandas, Faker, sqlalchemy, dbt-postgres

python data_generator.py                  # генерація + завантаження в raw

cd hotel_dbt && export DBT_PROFILES_DIR=. && dbt run && dbt test && dbt docs serve --port 8081

# Airflow — окреме середовище
python3.12 -m venv venv-airflow && source venv-airflow/bin/activate
pip install "apache-airflow==2.10.5" --constraint \
  "https://raw.githubusercontent.com/apache/airflow/constraints-2.10.5/constraints-3.12.txt"
export AIRFLOW_HOME=$(pwd)/airflow
airflow db migrate
airflow users create --username admin --password admin --firstname Data --lastname Engineer \
  --role Admin --email admin@example.com
airflow webserver --port 8080    # + airflow scheduler у другому терміналі
```

Metabase: http://localhost:3000 (підключення до БД: host `dwh_postgres`, database `hotel_dwh`).

## Результати

**ЛР №3 — граф DAG, усі таски SUCCESS:**

![Airflow DAG graph](images/lab3_airflow_graph.png)

**ЛР №4 — дашборд `Hotel DWH — Analytics`:**

![Metabase dashboard](images/lab4_metabase_dashboard.png)

| Динаміка бронювань (Line) | Топ-5 гостей (Bar, Join) |
|---|---|
| ![Динаміка бронювань](images/lab4_metabase_dynamics.png) | ![Топ-5 гостей](images/lab4_metabase_top5.png) |

**ЛР №4 — Data Lineage (raw_hotel → stg_* → fct_*):**

![dbt lineage](images/lab4_dbt_lineage.png)

Метрики проєкту: 5 таблиць у raw (12 588 рядків) → 10 моделей dbt → 24 тести PASS →
3 таски DAG SUCCESS → 2 BI-питання в Metabase.

## Нотатки щодо середовища (macOS 26, Apple Silicon)

Системний Python 3.9 (Command Line Tools) і нативний `setproctitle` несумісні з macOS 26 —
процеси падають у `_os_log_preferences_refresh` після `fork()`. Тому в проєкті:

- Python 3.12 у venv-ах, а не системний 3.9;
- таски Airflow виконуються в окремому інтерпретаторі (`CAN_FORK` вимкнено для darwin);
- metadata Airflow — у PostgreSQL (`airflow_meta`), а не в SQLite;
- DAG-и запускаються через `airflow webserver`/`scheduler`; UI на Flask (без gunicorn-форків).

"""
DAG: hotel_elt_pipeline
Конвеєр ELT для мережі готелів (варіант 28).

extract_and_load_raw_data  ->  dbt_run_transformations  ->  dbt_test_transformations
   (PythonOperator, ЛР №1)          (BashOperator, ЛР №2)        (BashOperator, dbt test)
"""

import os
import sys
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator

PROJECT_DIR = os.environ.get(
    "HOTEL_PROJECT_DIR", os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
)
SCRIPTS_DIR = os.path.join(os.path.dirname(__file__), "scripts")

# Щоб Python бачив наші скрипти (data_generator.py з ЛР №1)
sys.path.insert(0, SCRIPTS_DIR)
sys.path.insert(0, PROJECT_DIR)

from data_generator import load_data_to_dwh  # noqa: E402

DBT_PROJECT_DIR = os.path.join(PROJECT_DIR, "hotel_dbt")
DBT_PROFILES_DIR = DBT_PROJECT_DIR
DBT_BIN = os.environ.get("DBT_BIN", os.path.join(PROJECT_DIR, "venv", "bin", "dbt"))

default_args = {
    "owner": "data_engineer",
    "depends_on_past": False,
    "start_date": datetime(2026, 1, 1),
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=5),
}

with DAG(
    dag_id="hotel_elt_pipeline",
    default_args=default_args,
    description="Конвеєр завантаження та трансформації даних мережі готелів",
    schedule_interval="@daily",
    catchup=False,
    tags=["hotel", "elt", "lab3"],
) as dag:

    extract_load_task = PythonOperator(
        task_id="extract_and_load_raw_data",
        python_callable=load_data_to_dwh,
    )

    dbt_run_task = BashOperator(
        task_id="dbt_run_transformations",
        bash_command=(
            f"{DBT_BIN} run --project-dir {DBT_PROJECT_DIR} "
            f"--profiles-dir {DBT_PROFILES_DIR}"
        ),
    )

    dbt_test_task = BashOperator(
        task_id="dbt_test_transformations",
        bash_command=(
            f"{DBT_BIN} test --project-dir {DBT_PROJECT_DIR} "
            f"--profiles-dir {DBT_PROFILES_DIR}"
        ),
    )

    extract_load_task >> dbt_run_task >> dbt_test_task

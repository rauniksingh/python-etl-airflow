from airflow import DAG
from airflow.operators.python import PythonOperator
from datetime import datetime
from pipeline import run

with DAG(
    "sales_pipeline",
    start_date=datetime(2025,1,1),
    schedule="@daily"
) as dag:

    PythonOperator(
        task_id="etl_job",
        python_callable=run
    )
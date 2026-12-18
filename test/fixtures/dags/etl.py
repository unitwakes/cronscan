import pendulum
from airflow import DAG
with DAG("etl", schedule="30 2 * * *", start_date=pendulum.datetime(2024, 1, 1, tz="America/Chicago")) as dag:
    pass
with DAG("once", schedule="@once") as d2: pass
from dagster import ScheduleDefinition
s = ScheduleDefinition(job=j, cron_schedule="0 6 * * *", execution_timezone="Europe/Madrid")

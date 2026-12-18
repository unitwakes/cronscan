import pendulum
from airflow import DAG
with DAG("a", schedule="0 3 * * *", start_date=pendulum.datetime(2024,1,1,tz="America/New_York")): pass
with DAG("b", schedule="0 4 * * *", start_date=datetime(2024,1,1)): pass

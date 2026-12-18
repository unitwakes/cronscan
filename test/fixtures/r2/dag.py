from airflow import DAG
from airflow.decorators import dag
import pendulum
def helper(): return DAG("x", schedule="0 1 * * *")
with DAG("a", schedule="0 2 * * *", default_args={"retries": 1}) as d: pass
with DAG(
    dag_id="b",
    schedule="0 3 * * *",
    start_date=pendulum.datetime(2024, 1, 1, tz="Asia/Tokyo"),
    tags=["x)"],
) as d: pass
other = foo(schedule="0 4 * * *")
dag2 = DAG("c", "0 5 * * *")
@dag(schedule="0 6 * * *", start_date=pendulum.datetime(2024,1,1,tz="Europe/Rome"))
def f(): pass
@dag(schedule=None)
def g(): schedule="0 7 * * *"
s = "DAG(schedule='0 8 * * *')"
with DAG("d", schedule_interval="@daily", timetable=None) as d: pass
with DAG("e", schedule=[Asset("x")]) as d: pass
with DAG("f", schedule=DatasetOrTimeSchedule(timetable=CronTriggerTimetable("0 9 * * *", timezone="UTC"), datasets=[x])) as d: pass
with DAG("g", schedule=CronDataIntervalTimetable("0 10 * * *", timezone=pendulum.timezone("Asia/Tokyo"))) as d: pass

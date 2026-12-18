from prefect import flow
from prefect.client.schemas.schedules import CronSchedule, Cron
s = Cron("0 9 * * 1", timezone="Europe/London")
my_flow.serve(name="x", cron="*/10 * * * *")

from dagster import ScheduleDefinition, schedule
a = ScheduleDefinition(job=j, cron_schedule="0 1 * * *", execution_timezone="Asia/Tokyo")
b = ScheduleDefinition(job=j, cron_schedule="0 2 * * *")
@schedule(cron_schedule="0 3 * * *", job=j)
def c(): pass

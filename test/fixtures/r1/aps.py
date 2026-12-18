from apscheduler.schedulers.blocking import BlockingScheduler
sched.add_job(f, 'cron', hour=8, minute=30)
t = CronTrigger(hour=4, timezone="Europe/Paris")
@sched.scheduled_job('cron', day_of_week='mon-fri', hour=5)
def g(): pass

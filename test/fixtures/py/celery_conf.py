from celery.schedules import crontab
beat_schedule = {
  "report": {"task": "t.report", "schedule": crontab(minute=0, hour=3, day_of_week="mon-fri")},
  "every": {"task": "t.x", "schedule": crontab()},
}
from apscheduler.triggers.cron import CronTrigger
t = CronTrigger.from_crontab("0 3 * * 1-5", timezone="UTC")

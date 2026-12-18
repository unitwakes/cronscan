from celery import Celery
app = Celery()
app.conf.timezone = "America/Chicago"
CELERY_BEAT_SCHEDULE = {
 "a": {"schedule": crontab(minute='*/15', day_of_month='1-7', day_of_week='mon')},
 "b": {"schedule": crontab('0', '4', '*')},
 "c": {"schedule": crontab(minute=0, hour=3)},
}

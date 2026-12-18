from celery.schedules import crontab
app.conf.beat_schedule = {
  'a': {'schedule': crontab(minute='0', hour='4,16', day_of_week='mon,fri')},
  'b': {'schedule': crontab(0, 0, 'mon-fri')},           # positional dow
  'c': {'schedule': crontab(minute=0, hour=0, day_of_month='1', month_of_year='1,7')},
  'd': {'schedule': crontab(minute="*/5", hour=("0"))},
  'e': {'schedule': crontab(minute=0, hour=0, day_of_week=(1, 2))},
  'f': {'schedule': crontab(minute=0, hour='*/6', day_of_week=settings.DOW)},
  'g': {'schedule': crontab(minute=0, hour=0, day_of_week='1-5', day_of_month='*/2')},
  'h': {'schedule': crontab(hour=1)},
  'i': {'schedule': crontab(minute=5, hour=1, ) },
  'j': {'task': 'a)b', 'schedule': crontab(minute=1, hour=2)},
  'k': {'schedule': crontab(minute='1', hour='2', day_of_week='sun-sat')},
  'l': {'schedule': crontab(minute='*/15', hour='8-17', day_of_week='1-5')},  # celery 1-5 = Mon-Fri
  'm': {'schedule': crontab(minute=0, hour=0, day_of_week='*', day_of_month='31')},
  'n': {'schedule': crontab(minute=0, hour=0, month_of_year='2', day_of_month='30')},
  'o': {'schedule': crontab(*args)},
  'p': {'schedule': crontab(minute=0, hour=0, day_of_week="mon")}  # crontab(minute=1, hour=1)
}

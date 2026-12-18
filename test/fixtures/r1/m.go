c := cron.New(cron.WithSeconds())
c.AddFunc("0 30 * * * *", f)
c.AddFunc("CRON_TZ=Asia/Tokyo 0 6 * * *", f)
c.AddFunc("@every 1h30m", f)

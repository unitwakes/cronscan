public static void Run([TimerTrigger("%Sched%")] TimerInfo t) {}
RecurringJob.AddOrUpdate("x", () => Do(), "0 3 * * *", new RecurringJobOptions { TimeZone = TimeZoneInfo.FindSystemTimeZoneById("Europe/Berlin") });

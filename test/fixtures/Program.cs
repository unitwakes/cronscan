public static void Run([TimerTrigger("0 */5 * * * *")] TimerInfo t) {}
RecurringJob.AddOrUpdate("x", () => Do(), "0 3 * * *");

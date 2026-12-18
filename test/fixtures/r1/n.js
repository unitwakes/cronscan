cron.schedule(
  '0 0 * * *', fn,
  { timezone: "Europe/Madrid" });
const j = new CronJob('0 0 12 * * *', fn, null, true, 'America/Los_Angeles');

cron.schedule('0 1 * * *', () => { x(')'); }, { timezone: 'Europe/Rome' });
cron.schedule('0 2 * * *', () => {});
cron.schedule('0 3 * * *', () => { foo({ timezone: 'Asia/Tokyo' }) });
// cron.schedule('0 4 * * *', f, { timezone: 'Asia/Tokyo' });
cron.schedule("0 5 * * *", async () => {
  await run({ tz: 'America/Chicago' });
});
new CronJob('0 6 * * *', () => {}, null, true);
new CronJob('0 7 * * *', () => {}, null, true, 'Asia/Tokyo');
new CronJob('0 8 * * *', () => { f('a, b') }, null, true, "Asia/Tokyo");
const s = `cron.schedule('0 9 * * *', f)`;

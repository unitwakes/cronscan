const cron = require("node-cron");
cron.schedule("0 3 * * *", () => {}, { timezone: "Asia/Kolkata" });
const { CronJob } = require("cron");
new CronJob("*/30 * * * * *", () => {});

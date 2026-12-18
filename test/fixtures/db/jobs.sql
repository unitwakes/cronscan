SELECT cron.schedule('nightly-vacuum', '0 3 * * *', 'VACUUM');
SELECT cron.schedule('process-queue', '30 seconds', 'CALL q()');

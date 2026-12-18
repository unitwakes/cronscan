select cron.schedule('0 4 * * *', 'select 2');
select cron.schedule('end', '0 0 $ * *', $$delete from x$$);
select cron.schedule('q', '90 seconds', 'call q()');

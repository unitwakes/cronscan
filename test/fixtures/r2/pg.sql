select cron.schedule('a', '0 3 * * *', $$insert into t values (1, 'x, y'), (2, '0 5 * * *')$$);
select cron.schedule('b', '*/5 * * * *', $cmd$select 'a','b' from t where c = '1 * * * *'$cmd$);
select cron.schedule('0 6 * * *', $$select ',' $$);
select cron.schedule(
  'c',
  '0 7 * * *',
  $$
  select 'it''s', '8 8 * * *';
  $$
);
-- cron.schedule('d','0 9 * * *','x');
select cron.schedule('e', '10 seconds', $$select 1$$);
select cron.schedule('f', '0 10 * * *', 'select ''a, b''');
select cron.unschedule('e');
select cron.schedule_in_database('g', '0 11 * * *', $$select 1$$, 'db');
select cron.schedule('h', '0 12 * * *', 'select 1'), cron.schedule('i', '0 13 * * *', 'select 2');
select cron.schedule('j', '0 14 * * 7', $$x$$);
select cron.schedule('k', '0 0 $ * *', $$x$$);
select cron.schedule('l', '$ * * * *', $$x$$);

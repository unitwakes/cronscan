const u = "http://x.com/a//b"; cron.schedule('1 0 * * *', f);
const re = /["']\/\//; cron.schedule('2 0 * * *', f);
const re2 = /'/g; cron.schedule('3 0 * * *', f);
const t = `see http://x // ${a} `; cron.schedule('4 0 * * *', f);
const t2 = `${ `nested ${"x"}` }`; cron.schedule('5 0 * * *', f);
x = a / b; // it's a comment with apostrophe
cron.schedule('6 0 * * *', f);
/* don't */ cron.schedule('7 0 * * *', f);
const s = 'it\'s'; cron.schedule('8 0 * * *', f);
const r = a.replace(/\//g, "/"); cron.schedule('9 0 * * *', f);
const d = x / 2 / 3; cron.schedule('10 0 * * *', f);
// cron.schedule('59 0 * * *', f);
const q = "/* not comment"; cron.schedule('11 0 * * *', f);
const z = '*/'; cron.schedule('12 0 * * *', f);
cron.schedule('13 0 * * *', f); // trailing 'quote
cron.schedule('14 0 * * *', f); /* multi
cron.schedule('59 1 * * *', f);
*/
cron.schedule('15 0 * * *', f);
const un = 'unterminated
cron.schedule('16 0 * * *', f);

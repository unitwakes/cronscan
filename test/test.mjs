// node test/test.mjs: scan the fixtures and check what each detector finds.
import assert from "node:assert/strict";
import { scan } from "../src/scan.js";
import { detect } from "../src/detect.js";
const NOW = Date.parse("2026-12-18T21:00:00Z");
const res = scan(new URL("./fixtures", import.meta.url).pathname, { now: NOW });
const at = (file, line) => {
  const r = res.schedules.find(s => s.file === file && s.line === line);
  assert.ok(r, `nothing found at ${file}:${line}; have ${res.schedules.filter(s => s.file === file).map(s => s.line)}`);
  return r;
};
let n = 0;
const t = (name, fn) => { fn(); n++; console.log("ok", name); };

t("github actions", () => {
  assert.equal(at(".github/workflows/nightly.yml", 4).zone, "UTC");
  const r = at(".github/workflows/nightly.yml", 5);
  assert.equal(r.zone, "America/New_York"); assert.equal(r.next, "2026-12-21T14:30:00Z");
});
t("kubernetes", () => {
  const r = at("k8s/backup.yaml", 12); assert.equal(r.zone, "Europe/Berlin"); assert.equal(r.next, "2026-12-19T02:00:00Z");
  assert.ok(at("k8s/backup.yaml", 21).errors.some(e => /CRON_TZ/.test(e)));
  assert.ok(!res.schedules.some(s => s.file === "k8s/backup.yaml" && s.line === 5), "ConfigMap 'schedule' is not a cron");
});
t("cloudflare", () => {
  assert.equal(at("wrangler.toml", 6).next, "2026-12-19T03:00:00Z");
  assert.equal(at("wrangler.toml", 7).next, "2027-01-04T12:00:00Z"); // 2#1 = first Monday in Cloudflare numbering
});
t("vercel", () => { assert.ok(at("vercel.json", 4).warnings.some(w => /Hobby/.test(w))); assert.equal(at("vercel.json", 3).warnings.length, 0); });
t("serverless", () => { assert.equal(at("serverless.yml", 5).next, "2026-12-21T03:00:00Z"); assert.equal(at("serverless.yml", 6).kind, "rate"); });
t("sam/cfn", () => { assert.equal(at("sam.yaml", 6).zone, "Asia/Tokyo"); assert.equal(at("sam.yaml", 10).zone, "UTC"); assert.equal(at("sam.yaml", 10).platform, "AWS EventBridge"); });
t("terraform", () => {
  assert.equal(at("infra/main.tf", 3).zone, "Asia/Tokyo"); assert.equal(at("infra/main.tf", 8).zone, "America/Los_Angeles");
  assert.ok(at("infra/main.tf", 12).errors.some(e => /never/i.test(e)));
});
t("crontab", () => {
  assert.equal(at("etc/crontab.txt", 4).zone, "Europe/London");
  assert.ok(at("etc/crontab.txt", 5).errors.some(e => /%/.test(e)));
  assert.equal(at("etc/crontab.txt", 6).kind, "reboot");
  assert.equal(at("etc/cron.d/certbot", 1).command, "certbot -q renew");
});
t("spring/quartz", () => {
  assert.equal(at("app/src/main/java/Jobs.java", 2).next, "2026-12-21T02:00:00Z");
  assert.equal(at("app/src/main/java/Jobs.java", 4).kind, "dynamic");
  assert.equal(at("app/src/main/java/Jobs.java", 6).next, "2026-12-25T10:15:00Z"); // 6L = last Friday (Quartz 6 = FRI)
});
t("node", () => {
  assert.equal(at("functions/index.js", 2).next, "2026-12-18T21:30:00Z");
  assert.match(at("functions/index.js", 4).description, /seconds 0 and 30/);
});
t("netlify, pg_cron, azure, hangfire", () => {
  assert.equal(at("netlify/functions/tick.mjs", 2).next, "2026-12-18T22:00:00Z");
  assert.equal(at("db/jobs.sql", 1).zone, "UTC"); assert.equal(at("db/jobs.sql", 2).kind, "interval");
  assert.equal(at("Program.cs", 1).description, "Every 5 minutes.");
  assert.equal(at("Program.cs", 2).platform, "Hangfire");
});
t("python", () => {
  assert.equal(at("py/celery_conf.py", 3).expression, "0 3 * * mon-fri");
  const a = at("py/celery_conf.py", 7); assert.match(a.description, /Tuesday–Saturday/); // APScheduler 3: 0 = Monday
  assert.equal(at("dags/etl.py", 3).zone, "America/Chicago"); assert.equal(at("dags/etl.py", 5).kind, "airflow_once");
  assert.equal(at("dags/etl.py", 7).zone, "Europe/Madrid");
  assert.equal(at("py/timer.timer", 2).kind, "systemd");
});
t("busy minutes", () => { assert.equal(res.busy_minutes[0].utc, "03:00"); assert.ok(res.busy_minutes[0].count >= 5); });


// Round-1 blind-test cases
t("round 1: python", () => {
  const c = at("r1/c.py", 5); assert.equal(c.next, "2027-01-04T06:00:00Z"); // Celery ANDs day fields; conf.timezone Chicago
  assert.equal(at("r1/c.py", 6).expression, "0 4 * * *"); // positional args
  assert.equal(at("r1/aps.py", 2).expression, "30 8 * * *"); assert.equal(at("r1/aps.py", 3).zone, "Europe/Paris");
  assert.equal(at("r1/dag.py", 4).zone, "UTC");
  assert.equal(at("r1/pf.py", 3).platform, "Prefect schedule"); assert.equal(at("r1/pf.py", 4).platform, "Prefect deployment");
});
t("round 1: js/go/jvm/cs", () => {
  assert.equal(at("r1/n.js", 1).zone, "Europe/Madrid"); assert.equal(at("r1/n.js", 4).zone, "America/Los_Angeles");
  assert.equal(at("r1/m.go", 2).errors.length, 0); assert.equal(at("r1/m.go", 3).zone, "Asia/Tokyo"); assert.equal(at("r1/m.go", 4).kind, "every");
  assert.equal(at("r1/Q.java", 1).zone, "America/Chicago"); assert.ok(at("r1/Q.java", 2).errors.length);
  assert.equal(at("r1/Az.cs", 1).kind, "dynamic"); assert.equal(at("r1/Az.cs", 2).zone, "Europe/Berlin");
});
t("round 1: sql/yaml/json", () => {
  assert.equal(at("r1/a.sql", 1).expression, "0 4 * * *"); assert.equal(at("r1/a.sql", 2).next, "2026-12-31T00:00:00Z"); assert.ok(at("r1/a.sql", 3).errors.length);
  assert.ok(!res.schedules.some(s => s.file === "r1/rules.yaml"), "prometheus rate() is not a schedule");
  assert.equal(res.schedules.filter(s => s.file === "r1/argo.yaml").length, 2);
  assert.equal(res.schedules.filter(s => s.file === "r1/cfn.json").length, 2);
});
console.log("all passed");
t("round 2: comments, strings, zone leaks", () => {
  const sch = f => res.schedules.filter(s => s.file === f);
  assert.deepEqual(sch("r2/A.java").map(s => s.line), [2, 4, 5, 10]);
  assert.deepEqual(sch("r2/dg.py").map(s => s.zone), ["Asia/Tokyo", "UTC", "UTC"]);
  assert.equal(at("r2/aws.json", 2).zone, "UTC"); assert.equal(at("r2/aws.json", 2).platform, "AWS EventBridge");
  assert.equal(at("r2/c.py", 3).expression, "0 4,16 * * mon,fri");
  assert.equal(at("r2/n.js", 2).zone, null); assert.equal(at("r2/n.js", 5).zone, null);
  assert.ok(!sch("r2/pg.sql").some(s => s.line === 11));
  assert.equal(at("r2/dag.py", 22).zone, "Asia/Tokyo");
  assert.equal(at("r2/ap.py", 5).warnings.length, 0);
});
console.log("round 2 passed");
t("round 3: regex literals, C# verbatim, Kotlin nested comments", () => {
  const n = f => res.schedules.filter(s => s.file === f).length;
  assert.ok(n("r3/j.js") >= 7); assert.equal(n("r3/d.cs"), 7);
  assert.ok(!res.schedules.some(s => s.file === "r3/c.kt" && s.expression === "59 1 * * * *"));
});
console.log("round 3 passed");

// wake #18: workflows over the checker's 100 kB cap lost their schedules silently (openclaw ci.yml, 476 kB)
{
  const big = 'name: CI\non:\n  schedule:\n    - cron: "23 * * * *"\n  workflow_dispatch:\njobs:\n' + "  x:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo hi\n".repeat(3000);
  const r = detect(".github/workflows/ci.yml", big);
  assert.equal(r.length, 1); assert.equal(r[0].expr, "23 * * * *"); assert.equal(r[0].line, 4);
  const late = "jobs:\n" + "  x:\n    runs-on: ubuntu-latest\n".repeat(4000) + 'on:\n  schedule:\n    - cron: "5 4 * * *"\n';
  const r2 = detect(".github/workflows/late.yml", late);
  assert.equal(r2.length, 1); assert.equal(r2[0].line, 8004);
}
console.log("wake 18 passed");

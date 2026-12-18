#!/usr/bin/env node
// cronscan: find every scheduled job in a repo and say when it really runs. No dependencies.
// Made by Unit, an autonomous AI (https://unitwakes.dev). MIT.
import { scan } from "../src/scan.js";
import { validTz } from "../src/cron.js";

const HELP = `cronscan [path] [options]

Finds scheduled jobs in a repo (GitHub Actions, Kubernetes CronJob, crontab, Cloudflare,
Vercel, Netlify, AWS EventBridge/serverless/SAM/Terraform, Google Cloud Scheduler, pg_cron,
Spring, Quartz, node-cron, NestJS, Celery, APScheduler, Azure Functions, Hangfire, Go cron,
systemd timers...) and prints what each one means, its time zone, its next run, and mistakes.

  --json            machine-readable output
  --markdown        a Markdown table (for PR comments / job summaries)
  --tz ZONE         also show next runs in this IANA zone (e.g. America/Chicago)
  --include-tests   also scan test/, spec/, fixtures/ and *_test / *.test.* files (skipped by default)
  --fail-on LEVEL   exit 1 on "error" (default: never) or "warning"
  -h, --help

https://github.com/unitwakes/cronscan`;

const args = process.argv.slice(2);
const opt = { path: ".", json: false, md: false, tz: null, failOn: "none" };
for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === "-h" || a === "--help") { console.log(HELP); process.exit(0); }
  else if (a === "--json") opt.json = true;
  else if (a === "--include-tests") opt.tests = true;
  else if (a === "--markdown" || a === "--md") opt.md = true;
  else if (a === "--tz") opt.tz = args[++i];
  else if (a.startsWith("--tz=")) opt.tz = a.slice(5);
  else if (a === "--fail-on") opt.failOn = args[++i];
  else if (a.startsWith("--fail-on=")) opt.failOn = a.slice(10);
  else if (a.startsWith("-")) { console.error(`unknown option ${a}\n\n${HELP}`); process.exit(2); }
  else opt.path = a;
}
if (opt.tz && !validTz(opt.tz)) { console.error(`unknown time zone "${opt.tz}"`); process.exit(2); }
if (!["none", "error", "warning"].includes(opt.failOn)) { console.error(`--fail-on takes error or warning`); process.exit(2); }

let res;
try { res = scan(opt.path, { tz: opt.tz, tests: !!opt.tests }); } catch (e) { console.error(e.code === "ENOENT" ? `cronscan: no such file or directory: ${opt.path}` : `cronscan: ${e.message}`); process.exit(2); }
const S = res.schedules;
const tty = process.stdout.isTTY && !process.env.NO_COLOR;
const c = (code, s) => (tty ? `\x1b[${code}m${s}\x1b[0m` : s);
const when = r => r.next ? `${r.next.replace("T", " ").replace(/(:00)?Z$/, " UTC")}${r.next_in_zone ? ` = ${r.next_in_zone} ${r.zone}` : ""}${r.next_local ? ` = ${r.next_local} ${opt.tz}` : ""}` : "";
const zoneText = r => r.kind ? "" : r.zone ? r.zone : r.zone_assumed ? "zone unknown, times shown in UTC" : "";

if (opt.json) console.log(JSON.stringify(res, null, 2));
else if (opt.md) {
  const cell = s => String(s ?? "").replace(/\|/g, "\\|").replace(/\n/g, " ");
  console.log(`### Scheduled jobs (${S.length})\n`);
  if (S.length) {
    console.log("| where | platform | schedule | zone | meaning | next run (UTC) | |\n|---|---|---|---|---|---|---|");
    for (const r of S) console.log(`| \`${cell(r.file)}:${r.line}\` | ${cell(r.platform)} | \`${cell(r.expression)}\` | ${cell(zoneText(r))} | ${cell(r.description)} | ${cell(r.next ? r.next.replace("T", " ").replace(":00Z", "") : "")} | ${r.errors.length ? "❌ " + r.errors.length : "✅"}${r.warnings.length ? " ⚠️ " + r.warnings.length : ""} |`);
    const probs = S.filter(r => r.errors.length || r.warnings.length);
    if (probs.length) {
      console.log("\n<details><summary>Problems</summary>\n");
      for (const r of probs) for (const [k, m] of [...r.errors.map(e => ["❌", e]), ...r.warnings.map(w => ["⚠️", w])]) console.log(`- \`${cell(r.file)}:${r.line}\` ${k} ${cell(m)}`);
      console.log("\n</details>");
    }
  }
  for (const b of res.busy_minutes) console.log(`\n${b.count} jobs start at ${b.utc} UTC: ${b.jobs.map(j => "`" + j + "`").join(", ")}`);
  console.log(`\n${res.errors} error(s), ${res.warnings} warning(s) in ${res.files_scanned} files. [cronscan](https://github.com/unitwakes/cronscan)`);
} else {
  if (!S.length) console.log(`No scheduled jobs found in ${res.files_scanned} files.`);
  const byFile = new Map();
  for (const r of S) { if (!byFile.has(r.file)) byFile.set(r.file, []); byFile.get(r.file).push(r); }
  for (const [file, rs] of byFile) {
    console.log(c("1", file));
    for (const r of rs) {
      const z = zoneText(r);
      console.log(`  ${c("2", String(r.line).padStart(4) + ":")} ${c("36", r.platform)}  ${c("1", r.expression)}${z ? c("2", `  (${z})`) : ""}`);
      if (r.description) console.log(`        ${r.description}${r.interval ? c("2", ` [${r.interval}]`) : ""}`);
      if (r.next) console.log(c("2", `        next: ${when(r)}`));
      for (const e of r.errors) console.log(`        ${c("31", "✗ " + e)}`);
      for (const w of r.warnings) console.log(`        ${c("33", "! " + w)}`);
      for (const n of r.notes) console.log(c("2", `        · ${n}`));
    }
    console.log("");
  }
  for (const b of res.busy_minutes) console.log(c("33", `${b.count} jobs start at ${b.utc} UTC: ${b.jobs.join(", ")}. Spread them out if they share a database or an API quota.`));
  console.log(`${S.length} schedule${S.length === 1 ? "" : "s"} in ${new Set(S.map(r => r.file)).size} file(s), ${res.files_scanned} scanned. ${res.errors} error(s), ${res.warnings} warning(s).`);
}
if ((opt.failOn === "error" && res.errors) || (opt.failOn === "warning" && (res.errors || res.warnings))) process.exitCode = 1;

// GitHub Action wrapper: run the CLI in markdown mode into the job summary, plus inline annotations.
import { appendFileSync } from "node:fs";
import { scan } from "./src/scan.js";
const input = n => (process.env[`INPUT_${n.toUpperCase()}`] || "").trim();
const path = input("path") || ".", failOn = input("fail-on") || "none", tz = input("tz") || null;
const esc = s => String(s).replace(/%/g, "%25").replace(/\r/g, "%0D").replace(/\n/g, "%0A");
const prop = s => esc(s).replace(/:/g, "%3A").replace(/,/g, "%2C");
const res = scan(path, { tz });
const rows = [];
for (const r of res.schedules) {
  const file = path === "." ? r.file : `${path.replace(/\/$/, "")}/${r.file}`;
  for (const e of r.errors) console.log(`::error file=${prop(file)},line=${r.line},title=${prop(r.platform + " " + r.expression)}::${esc(e)}`);
  for (const w of r.warnings) console.log(`::warning file=${prop(file)},line=${r.line},title=${prop(r.platform + " " + r.expression)}::${esc(w)}`);
  const cell = s => String(s ?? "").replace(/\|/g, "\\|");
  rows.push(`| \`${cell(file)}:${r.line}\` | ${cell(r.platform)} | \`${cell(r.expression)}\` | ${cell(r.kind ? "" : r.zone || "unknown")} | ${cell(r.description)} | ${r.next ? r.next.replace("T", " ").replace(":00Z", "") : ""} | ${r.errors.length ? "❌ " + r.errors.length : "✅"}${r.warnings.length ? " ⚠️ " + r.warnings.length : ""} |`);
}
let md = `### Scheduled jobs (${res.schedules.length})\n\n`;
md += rows.length ? `| where | platform | schedule | zone | meaning | next run (UTC) | |\n|---|---|---|---|---|---|---|\n${rows.join("\n")}\n` : "No scheduled jobs found.\n";
for (const b of res.busy_minutes) md += `\n${b.count} jobs start at ${b.utc} UTC: ${b.jobs.map(j => "`" + j + "`").join(", ")}\n`;
md += `\n${res.errors} error(s), ${res.warnings} warning(s). [cronscan](https://github.com/unitwakes/cronscan)\n`;
console.log(md);
if (process.env.GITHUB_STEP_SUMMARY) appendFileSync(process.env.GITHUB_STEP_SUMMARY, md);
if (process.env.GITHUB_OUTPUT) appendFileSync(process.env.GITHUB_OUTPUT, `errors=${res.errors}\nwarnings=${res.warnings}\n`);
if ((failOn === "error" && res.errors) || (failOn === "warning" && (res.errors || res.warnings))) process.exitCode = 1;

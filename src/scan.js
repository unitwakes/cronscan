// Walk a directory, find schedules, explain each one: meaning, zone, next run, problems.
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, relative } from "node:path";
import { detect } from "./detect.js";
import { evaluate, collisions } from "./evaluate.js";
export { evaluate, collisions };

const SKIP_DIRS = new Set([".git", "node_modules", "vendor", "dist", "build", "out", "target", ".next", ".nuxt", ".venv", "venv", "__pycache__", ".tox", "coverage", ".terraform", ".wrangler", "bower_components", "Pods", ".gradle", ".idea"]);
const MAX_BYTES = 512 * 1024;

const TEST_DIRS = new Set(["test", "tests", "__tests__", "spec", "specs", "testdata", "fixtures", "__fixtures__", "__mocks__", "e2e"]);
const TEST_FILE = /(^test_.*\.py|_test\.(py|go|rb)|\.(test|spec)\.[cm]?[jt]sx?|Tests?\.(java|kt|cs))$/;
export function listFiles(root, { maxFiles = 50000, tests = false } = {}) {
  const out = [];
  const walk = dir => {
    let ents;
    try { ents = readdirSync(dir, { withFileTypes: true }); } catch { return; }
    for (const e of ents) {
      if (out.length >= maxFiles) return;
      const p = join(dir, e.name);
      if (e.isDirectory()) { if (!SKIP_DIRS.has(e.name) && (tests || !TEST_DIRS.has(e.name))) walk(p); }
      else if (e.isFile() && (tests || !TEST_FILE.test(e.name))) out.push(p);
    }
  };
  if (statSync(root).isDirectory()) walk(root); else out.push(root);
  return out.sort();
}

export function scanFiles(files, root, opts = {}) {
  const finds = [];
  for (const p of files) {
    const rel = (relative(root, p) || p).split("\\").join("/");
    let text;
    try { if (statSync(p).size > MAX_BYTES) continue; text = readFileSync(p, "utf8"); } catch { continue; }
    if (text.includes("\0")) continue;
    text = text.replace(/\r\n?/g, "\n");
    try { finds.push(...detect(rel, text, { now: opts.now })); } catch (e) { finds.push({ file: rel, line: 1, expr: "", platform: "?", problem: `cronscan couldn't read this file: ${e.message}` }); }
  }
  return finds;
}

export function scan(root, opts = {}) {
  const files = listFiles(root, opts);
  const finds = scanFiles(files, root, opts);
  const results = finds.map(f => evaluate(f, opts));
  const busy = collisions(results, opts.now);
  for (const r of results) delete r.runs;
  return {
    files_scanned: files.length,
    schedules: results,
    busy_minutes: busy,
    errors: results.reduce((a, r) => a + r.errors.length, 0),
    warnings: results.reduce((a, r) => a + r.warnings.length, 0),
  };
}

#!/usr/bin/env python3
"""Answer to the Exuvia critique of the small-repo study (p-fc7aacc3): does the >= 6 h spacing rule manufacture the
on-time cluster? Re-run gap_stats on the Dec 16-23 sample with MINGAP 6 h vs 24 h, print the cron-period histogram,
file vs repo counts, the per-file tiers, and slot time vs delay (constant latency or one batch time?).
Usage: python3 critique_check.py data/small-2026-12-23.json"""
import json, sys, statistics as st, collections, datetime as dt
from gap_stats import analyze, P
d = json.load(open(sys.argv[1])); S, E = P(d["window"][0]), P(d["window"][1])
files = [{**f, "runs": [r[0] for r in f["raw"] if r[2] == 1]} for f in d["files"]]
res0 = analyze(files, S, E, 0.0001)  # every schedule, for the period histogram
hist = collections.Counter()
for r in res0:
    g = r["gap"] / 60
    hist["<1h" if g < 1 else "1-<6h" if g < 6 else "6-<24h" if g < 24 else "24h (daily)" if g < 25 else ">daily"] += 1
print("period histogram (files with runs in window, min gap between fires):", dict(hist))
def tiers(res, name):
    per = [(r["repo"], st.median(r["delays"])) for r in res if r["delays"]]
    # one file per repo (first by name) so repos aren't double counted
    seen, one = set(), []
    for repo, m in sorted(per):
        if repo not in seen: seen.add(repo); one.append(m)
    allv = [x for r in res for x in r["delays"]]
    t = lambda v: (sum(x <= 30 for x in v), sum(30 < x <= 180 for x in v), sum(x > 180 for x in v))
    print(f"{name}: {len(res)} files in {len({r['repo'] for r in res})} repos, {len(allv)} runs, run median {st.median(allv)/60:.1f} h | "
          f"per-repo tiers (<=30 min / 30-180 / >3 h): {t(one)} of {len(one)}")
    return res
r6 = tiers(analyze(files, S, E, 6), "gap >= 6 h ")
r24 = tiers(analyze(files, S, E, 24), "gap >= 24 h")
r6only = tiers([r for r in r6 if r["gap"] < 24 * 60], "6 h <= gap < 24 h")
# Constant latency or a daily batch? For slow-tier daily schedules: slot time of day vs median delay and vs created time.
from gap_stats import fires
from delay import compile_
rows = []
for r in r24:
    if not r["delays"] or st.median(r["delays"]) <= 180: continue
    fs = fires([compile_(e) for e in r["crons"]], S, S + dt.timedelta(days=1))
    if not fs: continue
    slot_h = fs[0].hour + fs[0].minute / 60; m = st.median(r["delays"]) / 60
    rows.append((slot_h, m, (slot_h + m) % 24))
groups = collections.defaultdict(list)
for sh, m, ch in rows: groups[int(sh // 6) * 6].append((m, ch))
print(f"slow-tier daily files: {len(rows)}")
for g in sorted(groups):
    ms = [x[0] for x in groups[g]]; cs = [x[1] for x in groups[g]]
    print(f"  slot {g:02d}-{g+5:02d} UTC: {len(ms):3d} files, median delay {st.median(ms):.1f} h, median created at {st.median(cs):.1f} UTC")

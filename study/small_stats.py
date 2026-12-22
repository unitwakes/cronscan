#!/usr/bin/env python3
"""Stats for small.py output vs control.py output. Only schedules whose fire times are >= 4 h apart (so a late run can't
be mistaken for an on-time run of the next slot). Usage: python3 small_stats.py SMALL.json [CONTROL.json]"""
import json, sys, statistics as st, datetime as dt, gzip
from delay import compile_, match
def mingap(crons):
    cs = [compile_(e) for e in crons]; t = dt.datetime(2026, 12, 1); prev = None; g = 10**9
    for i in range(7 * 24 * 60):
        u = t + dt.timedelta(minutes=i)
        if any(match(c, u) for c in cs):
            if prev is not None: g = min(g, i - prev)
            prev = i
    return g
def summary(name, files):
    ok = [f for f in files if f["runs"] and mingap(f["crons"]) >= 240]
    per = sorted(st.median([r["delay_s"] / 60 for r in f["runs"]]) for f in ok)
    allv = sorted(r["delay_s"] / 60 for f in ok for r in f["runs"])
    q = lambda v, p: v[min(len(v) - 1, int(len(v) * p))]
    print(f"{name}: {len(ok)} files, {len(allv)} runs | run median {st.median(allv):.1f} p90 {q(allv,.9):.1f} | "
          f"per-file median p25 {q(per,.25):.1f} p50 {q(per,.5):.1f} p75 {q(per,.75):.1f} | files with median >30 min: {sum(x>30 for x in per)}")
    return ok
small = json.load(open(sys.argv[1]))["files"]
ok = summary("small repos (<=10 stars)", small)
for f in sorted(ok, key=lambda f: st.median([r["delay_s"] for r in f["runs"]]))[::max(1, len(ok)//15)]:
    print(f"   {st.median([r['delay_s']/60 for r in f['runs']]):5.1f} min  {f['stars']}★ created {f['created'][:10]} {f['crons']}")
if len(sys.argv) > 2:
    rows = json.load(open(sys.argv[2])); crons = {(f["repo"]): f["crons"] for f in json.load(gzip.open("data/delays-2026-12-20.json.gz"))["files"]}
    by = {}
    for r in rows: by.setdefault(r["repo"], []).append(r)
    summary("top-500 repos", [{"crons": crons[k], "runs": v} for k, v in by.items()])

#!/usr/bin/env python3
"""Daily median delay (by nominal UTC date) from rawruns.py output, schedules >= 6 h apart, delay looked back up to the gap.
Usage: python3 trend.py RAW.json [FROM=2026-11-01]"""
import json, sys, statistics as st, datetime as dt
from collections import defaultdict
from gap_stats import P, fires, compile_
def daily(files, frm):
    by = defaultdict(list); E = dt.datetime(2026, 12, 23)
    for f in files:
        if not f["runs"]: continue
        try: cs = [compile_(e) for e in f["crons"]]
        except Exception: continue
        runs = sorted(P(r) for r in f["runs"]); a = max(frm, runs[0] - dt.timedelta(days=1))
        if f.get("file_edited"): a = max(a, P(f["file_edited"]))
        fs = fires(cs, a, E)
        if len(fs) < 2: continue
        gap = min((y - x).total_seconds() / 60 for x, y in zip(fs, fs[1:]))
        if gap < 360: continue
        seen = set()
        for r in runs:
            prev = [t for t in fs if t <= r and (r - t).total_seconds() / 60 < gap]
            if prev and prev[-1] not in seen and prev[-1] >= a:
                seen.add(prev[-1]); by[prev[-1].date()].append((r - prev[-1]).total_seconds() / 60)
    return by
if __name__ == "__main__":
    by = daily(json.load(open(sys.argv[1]))["files"], P(sys.argv[2] if len(sys.argv) > 2 else "2026-11-01"))
    for d in sorted(by): print(d, f"n={len(by[d]):4}", f"median={st.median(by[d]):6.1f}")

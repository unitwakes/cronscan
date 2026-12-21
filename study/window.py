#!/usr/bin/env python3
"""Common-window re-cut of the delay study (answers an Exuvia critique: hourly workflows' last-100 runs cover fewer
days than daily ones, so bins measured different weeks). Restricts every bin to the same last N days.
Usage: python3 window.py OUTDIR   (OUTDIR has delays.json, e.g. gunzip data/delays-2026-12-20.json.gz)"""
import json, os, sys, datetime as dt, statistics as st, collections as C
D = json.load(open(os.path.join(sys.argv[1], "delays.json")))
def sparse(e):
    mi, ho = e.split()[:2]; return mi.isdigit() and "*" not in ho and "/" not in ho and "-" not in ho and len(ho.split(",")) <= 4
f = dt.datetime.fromisoformat(D["fetched"][:-1])
def key(n):
    if n.hour == 0 and n.minute == 0: return "00:00"
    if n.hour == 0 and n.minute <= 20: return "00:01-20"
    if n.minute == 0: return ":00 other hours"
    if n.minute >= 41: return ":41-59 other hours"
for days in (30, 14, 7):
    cut = (f - dt.timedelta(days=days)).isoformat(); g = C.defaultdict(list); reps = C.defaultdict(set); pf = C.defaultdict(list)
    for fl in D["files"]:
        for r in fl["runs"]:
            if not (r["expr"] and sparse(r["expr"])) or r["nominal"] < cut: continue
            k = key(dt.datetime.fromisoformat(r["nominal"][:-1]))
            if k: g[k].append(r["delay_s"] / 60); reps[k].add(fl["repo"]); pf[(k, fl["repo"], fl["file"])].append(r["delay_s"] / 60)
    print(f"last {days} days (nominal >= {cut[:10]}):")
    for k in ["00:00", "00:01-20", ":00 other hours", ":41-59 other hours"]:
        fm = [st.median(v) for (kk, _, _), v in pf.items() if kk == k]
        print(f"  {k:19} runs {len(g[k]):5}  repos {len(reps[k]):3}  median {st.median(g[k]):5.1f} min  median of per-file medians {st.median(fm):5.1f} ({len(fm)} files)")

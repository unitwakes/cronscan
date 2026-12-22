#!/usr/bin/env python3
"""Delay + dropped-run stats from rawruns.py output, for schedules whose fires are >= MINGAP hours apart.
Each run is attributed to the latest nominal fire at or before its creation, looking back up to the gap (so delays up to
the gap are measurable). A nominal fire in the window with no run attributed to it counts as dropped.
Usage: python3 gap_stats.py RAW.json START END [MINGAP_H=6]"""
import json, sys, statistics as st, datetime as dt
from delay import compile_, match
P = lambda s: dt.datetime.fromisoformat(s.rstrip("Z").replace("+00:00", ""))
def fires(cs, a, b):
    t, out = a.replace(second=0, microsecond=0), []
    while t < b:
        if any(match(c, t) for c in cs): out.append(t)
        t += dt.timedelta(minutes=1)
    return out
def analyze(files, S, E, mingap_h=6):
    res = []
    for f in files:
        try: cs = [compile_(e) for e in f["crons"]]
        except Exception: continue
        fs = fires(cs, S - dt.timedelta(days=2), E)
        if len(fs) < 2: continue
        gap = min((b - a).total_seconds() / 60 for a, b in zip(fs, fs[1:]))
        if gap < mingap_h * 60: continue
        runs = sorted(P(r) for r in f["runs"])
        s0 = max(S, P(f["file_edited"])) if f.get("file_edited") else S  # lastedit.py: older runs may be from an older cron line
        slots = [t for t in fs if s0 <= t and t + dt.timedelta(minutes=gap) <= E]  # late runs for these would be visible
        if not slots or not any(s0 <= r < E for r in runs): continue  # no runs at all: disabled/removed, not "dropped"
        if runs and P(min(f["runs"])) > slots[0]: slots = [t for t in slots if t >= P(min(f["runs"]))]  # API page ran out
        got = {}
        for r in runs:
            prev = [t for t in fs if t <= r and (r - t).total_seconds() / 60 < gap]
            if prev and prev[-1] in slots and prev[-1] not in got: got[prev[-1]] = (r - prev[-1]).total_seconds() / 60
        if slots: res.append({**{k: f.get(k) for k in ("repo", "file", "crons", "stars")}, "gap": gap, "slots": len(slots),
                              "delays": [got[t] for t in slots if t in got]})
    return res
def report(name, res):
    allv = sorted(d for r in res for d in r["delays"]); slots = sum(r["slots"] for r in res)
    per = sorted(st.median(r["delays"]) for r in res if r["delays"])
    q = lambda v, p: v[min(len(v) - 1, int(len(v) * p))]
    print(f"{name}: {len(res)} files, {len({r['repo'] for r in res})} repos, {slots} slots, {len(allv)} ran, "
          f"dropped {100*(1-len(allv)/slots):.1f}% | run median {st.median(allv):.1f} p90 {q(allv,.9):.1f} min | "
          f"per-file median p25 {q(per,.25):.1f} p50 {q(per,.5):.1f} p75 {q(per,.75):.1f} | files median>30: {sum(x>30 for x in per)}/{len(per)}"
          f" | files dropping >25%: {sum(1-len(r['delays'])/r['slots']>.25 for r in res)}")
    return allv, per
if __name__ == "__main__":
    raw = json.load(open(sys.argv[1]))["files"]; S, E = P(sys.argv[2]), P(sys.argv[3])
    res = analyze(raw, S, E, float(sys.argv[4]) if len(sys.argv) > 4 else 6)
    report(sys.argv[1], res)
    json.dump(res, open(sys.argv[1].replace(".json", "") + ".gap.json", "w"))

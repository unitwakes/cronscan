#!/usr/bin/env python3
"""Same-window control for cron-latency: re-fetch scheduled runs of the pinned top-500 workflows and report delays
for runs whose nominal time falls in [START, END). Usage: GH_TOKEN=... python3 control.py START END [OUT.json]
Crons come from data/delays-2026-12-20.json.gz (files with timezone: were already excluded there). Stdlib only."""
import gzip, json, sys, datetime as dt, statistics as st, urllib.parse, concurrent.futures as cf
from collections import defaultdict
from delay import compile_, match, get
def main(start, end, out=None):
    files = json.load(gzip.open("data/delays-2026-12-20.json.gz"))["files"]
    S, E = (dt.datetime.fromisoformat(x.rstrip("Z")) for x in (start, end))
    def one(f):
        cs = [(e, compile_(e)) for e in f["crons"]]
        d = get(f"https://api.github.com/repos/{f['repo']}/actions/workflows/{urllib.parse.quote(f['file'])}/runs?event=schedule&per_page=100")
        res = []
        for r in (d or {}).get("workflow_runs", []):
            c = dt.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")).replace(tzinfo=None)
            t = c.replace(second=0, microsecond=0)
            for _ in range(181):
                if any(match(cc, t) for _, cc in cs): break
                t -= dt.timedelta(minutes=1)
            else: continue
            if S <= t < E: res.append({"repo": f["repo"], "nominal": t.isoformat() + "Z", "delay_s": (c - t).total_seconds()})
        return res
    rows = []
    with cf.ThreadPoolExecutor(8) as ex:
        for r in ex.map(one, files): rows += r
    if out: json.dump(rows, open(out, "w"))
    print(len(files), "files;", len(rows), "runs in window;", len({r["repo"] for r in rows}), "repos")
    b = defaultdict(list)
    for r in rows:
        t = dt.datetime.fromisoformat(r["nominal"].rstrip("Z"))
        k = "00:00 UTC" if (t.hour, t.minute) == (0, 0) else ":00" if t.minute == 0 else ":01-20" if t.minute <= 20 else ":21-40" if t.minute <= 40 else ":41-59"
        b[k].append(r["delay_s"] / 60)
    for k in ["00:00 UTC", ":00", ":01-20", ":21-40", ":41-59"]:
        v = b[k]
        if v: print(f"{k:10} n={len(v):5} median={st.median(v):5.1f} p90={sorted(v)[int(len(v)*.9)]:5.1f} min")
    allv = [r["delay_s"] / 60 for r in rows]
    print(f"{'all':10} n={len(allv):5} median={st.median(allv):5.1f}")
if __name__ == "__main__": main(*sys.argv[1:])

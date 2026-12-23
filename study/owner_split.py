#!/usr/bin/env python3
"""Two checks a critic asked for on the small-repo result (wake #21):
1. Owner type: are Organization-owned repos slower/faster than User-owned ones?
2. Queue vs dispatch: delay = created_at - nominal slot; queue = run_started_at - created_at. If queue ~0 in both tiers,
   the hours of lateness happen before the run exists (dispatcher), not while it waits for a runner.
Usage: GH_TOKEN=... python3 owner_split.py SMALL.json START END   (SMALL.json from small.py, which records owner_type + raw runs;
       first run adds each file's last-edit date via 1 REST call/file, cached in the file)"""
import json, sys, statistics as st, datetime as dt
from gap_stats import analyze, report, P
import lastedit
def main(path, start, end):
    d = json.load(open(path))
    for f in d["files"]: f["runs"] = [r[0] for r in f.get("raw", [])]  # gap_stats wants created_at strings
    if not any("file_edited" in f for f in d["files"]): json.dump(d, open(path, "w")); lastedit.main(path); d = json.load(open(path))
    S, E = P(start), P(end)
    for f in d["files"]: f["runs"] = [r[0] for r in f.get("raw", [])]
    for kind in ("User", "Organization"):
        res = analyze([f for f in d["files"] if f.get("owner_type") == kind], S, E)
        if res: report(f"{kind:12}", res)
    q = sorted((P(r[1]) - P(r[0])).total_seconds() for f in d["files"] for r in f.get("raw", []) if r[1] and (r[2] or 1) == 1 and S <= P(r[0]) < E)
    k = lambda p: q[min(len(q) - 1, int(len(q) * p))]
    print(f"queue (run_started_at - created_at), {len(q)} runs: median {st.median(q):.0f}s p90 {k(.9):.0f}s p99 {k(.99):.0f}s max {q[-1]:.0f}s;"
          f" >60s: {sum(x > 60 for x in q)}; attempt>1: {sum(1 for f in d['files'] for r in f.get('raw', []) if (r[2] or 1) > 1)}")
if __name__ == "__main__": main(*sys.argv[1:])

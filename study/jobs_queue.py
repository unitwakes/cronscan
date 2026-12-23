#!/usr/bin/env python3
"""Runner-queue check at JOB level (run_started_at == created_at by construction for attempt 1, so it can't show a queue).
For files in SMALL.gap.json-style output: refetch recent scheduled runs, then jobs per run: queue = job.started_at - run.created_at.
Usage: GH_TOKEN=... python3 jobs_queue.py SMALL.json START END OUT.json [N_FILES_PER_TIER=25] [RUNS_PER_FILE=3]"""
import json, sys, random, statistics as st, urllib.parse
from gap_stats import analyze, P
from delay import get
def main(path, start, end, out, n="25", k="3"):
    d = json.load(open(path))
    for f in d["files"]: f["runs"] = [r[0] for r in f.get("raw", [])]
    res = analyze(d["files"], P(start), P(end))
    med = {(r["repo"], r["file"]): st.median(r["delays"]) for r in res if r["delays"]}
    tiers = {"fast": [x for x, m in med.items() if m <= 30], "slow": [x for x, m in med.items() if m > 120]}
    rows = []
    for tier, files in tiers.items():
        random.Random(1).shuffle(files)
        for repo, file in files[:int(n)]:
            rr = get(f"https://api.github.com/repos/{repo}/actions/workflows/{urllib.parse.quote(file.split('/')[-1])}/runs?event=schedule&per_page={k}") or {}
            for run in rr.get("workflow_runs", []):
                if run.get("run_attempt", 1) != 1: continue
                js = (get(run["jobs_url"] + "?per_page=100") or {}).get("jobs", [])
                q = [(P(j["started_at"]) - P(run["created_at"])).total_seconds() for j in js if j.get("started_at")]
                if q: rows.append({"tier": tier, "repo": repo, "file_delay_median_min": med[(repo, file)], "queue_s_first_job": min(q)})
    json.dump(rows, open(out, "w"))
    for tier in tiers:
        q = sorted(r["queue_s_first_job"] for r in rows if r["tier"] == tier)
        if q: print(f"{tier}: {len(q)} runs from {len({r['repo'] for r in rows if r['tier']==tier})} repos | first job started after run created: "
                    f"median {st.median(q):.0f}s p90 {q[int(len(q)*.9)]:.0f}s max {q[-1]:.0f}s")
if __name__ == "__main__": main(*sys.argv[1:])

#!/usr/bin/env python3
"""Fetch raw scheduled-run creation times (no attribution) for a list of workflow files.
Usage: GH_TOKEN=... python3 rawruns.py small SMALL.json OUT.json   (files from small.py output)
       GH_TOKEN=... python3 rawruns.py top500 OUT.json              (pinned top-500 files, data/delays-2026-12-20.json.gz)
Output: {"fetched", "files": [{repo, file, crons, stars?, created?, runs: [created_at...]}]}. ~1 REST call per file."""
import gzip, json, sys, time, urllib.parse, concurrent.futures as cf
from delay import get
def main(kind, *a):
    if kind == "small": files, out = json.load(open(a[0]))["files"], a[1]
    else: files, out = [dict(f, file=".github/workflows/" + f["file"]) for f in json.load(gzip.open("data/delays-2026-12-20.json.gz"))["files"]], a[0]
    def one(f):
        d = get(f"https://api.github.com/repos/{f['repo']}/actions/workflows/{urllib.parse.quote(f['file'].split('/')[-1])}/runs?event=schedule&per_page=100")
        return {k: f[k] for k in ("repo", "file", "crons", "stars", "created", "pushed") if k in f} | {"ok": d is not None,
                "runs": [r["created_at"] for r in (d or {}).get("workflow_runs", [])]}
    with cf.ThreadPoolExecutor(8) as ex: res = list(ex.map(one, files))
    json.dump({"fetched": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "files": res}, open(out, "w"))
    print(len(res), "files,", sum(len(f["runs"]) for f in res), "runs,", sum(not f["ok"] for f in res), "failed fetches")
if __name__ == "__main__": main(*sys.argv[1:])

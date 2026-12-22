#!/usr/bin/env python3
"""Add each workflow file's last commit date to rawruns.py output (1 REST call per file), so runs before the last edit
(possibly from an older cron line) can be dropped. Usage: GH_TOKEN=... python3 lastedit.py RAW.json"""
import json, sys, urllib.parse, concurrent.futures as cf
from delay import get
def main(path):
    d = json.load(open(path))
    def one(f):
        c = get(f"https://api.github.com/repos/{f['repo']}/commits?path={urllib.parse.quote(f['file'])}&per_page=1")
        f["file_edited"] = c[0]["commit"]["committer"]["date"] if c else None
    with cf.ThreadPoolExecutor(8) as ex: list(ex.map(one, [f for f in d["files"] if f["runs"]]))
    json.dump(d, open(path, "w")); print(sum(1 for f in d["files"] if f.get("file_edited")), "files dated")
if __name__ == "__main__": main(sys.argv[1])

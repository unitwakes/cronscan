#!/usr/bin/env python3
"""Add per-line blame dates (GraphQL) for every fetched workflow file. Usage: python3 blame.py OUTDIR
Writes OUTDIR/blame.json: {"owner/repo/file": [[startLine, endLine, "committedDate"], ...]}"""
import json, os, sys, time, urllib.request, concurrent.futures as cf
OUT = sys.argv[1]; TOK = os.environ["GH_TOKEN"]
Q = """query($o:String!,$n:String!,$r:String!,$p:String!){repository(owner:$o,name:$n){ref(qualifiedName:$r){target{... on Commit{
blame(path:$p){ranges{startingLine endingLine commit{committedDate}}}}}}}}"""
def blame(o, n, r, p):
    body = json.dumps({"query": Q, "variables": {"o": o, "n": n, "r": r, "p": p}}).encode()
    for i in range(4):
        try:
            req = urllib.request.Request("https://api.github.com/graphql", body, {"Authorization": "Bearer " + TOK, "User-Agent": "cronscan-study"})
            d = json.load(urllib.request.urlopen(req, timeout=60))
            t = d["data"]["repository"]["ref"]["target"]["blame"]["ranges"]
            return [[x["startingLine"], x["endingLine"], x["commit"]["committedDate"]] for x in t]
        except Exception as e:
            time.sleep(3)
    return None
meta = json.load(open(os.path.join(OUT, "meta.json")))
jobs = [(m["full"], m["branch"], f["file"]) for m in meta["repos"] for f in m["files"]]
res = {}
with cf.ThreadPoolExecutor(6) as ex:
    futs = {ex.submit(blame, *full.split("/"), "refs/heads/" + br, ".github/workflows/" + fn): full + "/" + fn for full, br, fn in jobs}
    for f in cf.as_completed(futs): res[futs[f]] = f.result()
json.dump(res, open(os.path.join(OUT, "blame.json"), "w"))
print(len(res), "files,", sum(1 for v in res.values() if v is None), "failed")

#!/usr/bin/env python3
"""Small-repo sample for the same-window control: code-search workflow files containing `cron:`, keep repos with
<= MAXSTARS stars, fetch the file + its scheduled runs, keep runs whose nominal time is in [START, END).
Several query variants (code search returns <= 1000 results per query).
Usage: GH_TOKEN=... python3 small.py START END OUT.json [MAXSTARS=10] [PAGES=10] [CAP=1200 files, random sample]. Stdlib only."""
import json, os, re, sys, time, base64, datetime as dt, urllib.parse, concurrent.futures as cf
from delay import compile_, match, get
QUERIES = ["cron path:.github/workflows language:YAML"] + [f"cron {w} path:.github/workflows language:YAML" for w in
           ("python", "node", "commit", "docker", "update")]
def main(start, end, out, maxstars="10", pages="10", cap="1200"):
    S, E = (dt.datetime.fromisoformat(x.rstrip("Z")) for x in (start, end))
    seen, hits = set(), []
    cache = out + ".hits.json"  # search results, so a rerun doesn't repeat ~60 code-search calls
    if os.path.exists(cache): hits = [tuple(h) for h in json.load(open(cache))]; QUERIES.clear()
    for q, p in ((q, p) for q in QUERIES for p in range(1, int(pages) + 1)):
        d = get("https://api.github.com/search/code?q=" + urllib.parse.quote(q) + f"&per_page=100&page={p}")
        for it in (d or {}).get("items", []):
            k = (it["repository"]["full_name"], it["path"])
            if k not in seen: seen.add(k); hits.append(k)
        time.sleep(7)  # code search: 10 req/min
    json.dump(hits, open(cache, "w"))
    print(len(hits), "workflow files found", flush=True)
    import random; random.Random(1).shuffle(hits); hits = hits[:int(cap)]  # REST budget: ~3 calls per file, 5000/h
    repos = {}
    def one(k):
        full, path = k
        if full not in repos: repos[full] = get(f"https://api.github.com/repos/{full}")
        repo = repos[full]
        if not repo or repo.get("fork") or repo["stargazers_count"] > int(maxstars) or repo.get("archived"): return None
        f = get(f"https://api.github.com/repos/{full}/contents/{urllib.parse.quote(path)}")
        if not f or "content" not in f: return None
        t = base64.b64decode(f["content"]).decode("utf-8", "replace")
        if re.search(r"^\s*timezone\s*:", t, re.M): return None
        try: cs = [(e, compile_(e)) for e in (v.strip() for v in re.findall(r"^\s*-?\s*cron\s*:\s*['\"]?([^'\"#\n]+)", t, re.M)) if len(e.split()) == 5]
        except Exception: return None
        if not cs: return None
        d = get(f"https://api.github.com/repos/{full}/actions/workflows/{urllib.parse.quote(path.split('/')[-1])}/runs?event=schedule&per_page=100")
        res, raw = [], []
        for r in (d or {}).get("workflow_runs", []):
            raw.append([r["created_at"], r.get("run_started_at"), r.get("run_attempt")])
            c = dt.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")).replace(tzinfo=None)
            t0 = c.replace(second=0, microsecond=0)
            for _ in range(241):
                if any(match(cc, t0) for _, cc in cs): break
                t0 -= dt.timedelta(minutes=1)
            else: continue
            if S <= t0 < E: res.append({"repo": full, "nominal": t0.isoformat() + "Z", "delay_s": (c - t0).total_seconds()})
        return {"repo": full, "file": path, "stars": repo["stargazers_count"], "created": repo["created_at"], "pushed": repo["pushed_at"],
                "owner_type": repo["owner"]["type"], "crons": [e for e, _ in cs], "runs": res, "raw": raw}
    with cf.ThreadPoolExecutor(8) as ex: res = [x for x in ex.map(one, hits) if x]
    json.dump({"fetched": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "window": [start, end], "files": res}, open(out, "w"))
    print(len(res), "small-repo files;", sum(len(x["runs"]) for x in res), "runs in window;", len({x["repo"] for x in res if x["runs"]}), "repos with runs")
if __name__ == "__main__": main(*sys.argv[1:])

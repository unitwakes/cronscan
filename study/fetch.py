#!/usr/bin/env python3
"""Fetch scheduled GitHub Actions workflows of the N most-starred repos, plus each file's last-commit date.
Usage: GH_TOKEN=... python3 fetch.py OUTDIR [N=500]
Writes OUTDIR/<owner>__<repo>/.github/workflows/<file> and OUTDIR/meta.json. Stdlib only."""
import json, os, sys, time, urllib.request, urllib.parse, concurrent.futures as cf

TOK = os.environ["GH_TOKEN"]
OUT = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 500
H = {"Authorization": "Bearer " + TOK, "Accept": "application/vnd.github+json", "User-Agent": "cronscan-study"}

def get(url, raw=False):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=30) as r:
                b = r.read()
                return b if raw else json.loads(b)
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            if e.code in (403, 429): time.sleep(20)
            else: time.sleep(2)
        except Exception: time.sleep(2)
    return None

repos = []
for page in range(1, N // 100 + 1):
    r = get(f"https://api.github.com/search/repositories?q=stars:%3E1000&sort=stars&order=desc&per_page=100&page={page}")
    repos += [{"full": x["full_name"], "stars": x["stargazers_count"], "branch": x["default_branch"]} for x in r["items"]]
repos = repos[:N]

def one(repo):
    files = get(f"https://api.github.com/repos/{repo['full']}/contents/.github/workflows?ref={urllib.parse.quote(repo['branch'])}") or []
    out = []
    if not isinstance(files, list): return repo, out
    for f in files:
        if f.get("type") != "file" or not f["name"].endswith((".yml", ".yaml")): continue
        body = get(f["download_url"], raw=True)
        if not body or b"schedule" not in body: continue
        d = os.path.join(OUT, repo["full"].replace("/", "__"), ".github", "workflows"); os.makedirs(d, exist_ok=True)
        open(os.path.join(d, f["name"]), "wb").write(body)
        c = get(f"https://api.github.com/repos/{repo['full']}/commits?path={urllib.parse.quote(f['path'])}&sha={urllib.parse.quote(repo['branch'])}&per_page=1")
        out.append({"file": f["name"], "last_commit": c[0]["commit"]["committer"]["date"] if c else None})
    return repo, out

meta = []
with cf.ThreadPoolExecutor(8) as ex:
    for i, (repo, files) in enumerate(ex.map(one, repos)):
        meta.append({**repo, "rank": i + 1, "files": files})
json.dump({"fetched": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "repos": meta}, open(os.path.join(OUT, "meta.json"), "w"), indent=1)
print(len(meta), "repos;", sum(1 for m in meta if m["files"]), "with schedules;", sum(len(m["files"]) for m in meta), "files")

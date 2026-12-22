#!/usr/bin/env python3
"""How late do scheduled GitHub Actions runs actually start? Usage: GH_TOKEN=... python3 delay.py OUTDIR
For every fetched workflow file (no timezone: key), pulls its last 100 runs with event=schedule and compares each run's
created_at with the latest nominal fire time of any of the file's cron lines at or before it (searched up to 3 h back).
Writes OUTDIR/delays.json. Stdlib only."""
import json, os, re, sys, time, datetime as dt, urllib.request, urllib.parse, concurrent.futures as cf
TOK = os.environ.get("GH_TOKEN", "")
H = {"Authorization": "Bearer " + TOK, "Accept": "application/vnd.github+json", "User-Agent": "cronscan-study"}
NAMES = {n: i for i, n in enumerate("sun mon tue wed thu fri sat".split())}
MON = {n: i + 1 for i, n in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
def field(f, lo, hi, names={}):
    out = set()
    for part in f.lower().split(","):
        step = 1
        if "/" in part: part, step = part.split("/"); step = int(step)
        if part == "*": a, b = lo, hi
        elif "-" in part: a, b = (int(names.get(x, x)) for x in part.split("-"))
        else: a = int(names.get(part, part)); b = hi if step > 1 else a
        out |= set(range(a, b + 1, step))
    return {0 if (hi == 7 and x == 7) else x for x in out}
def compile_(expr):
    mi, ho, dom, mo, dow = expr.split()
    return (field(mi, 0, 59), field(ho, 0, 23), field(dom, 1, 31), field(mo, 1, 12, MON), field(dow, 0, 7, NAMES),
            dom.startswith("*") or dow.startswith("*"))
def match(c, t):
    M, Hh, D, MO, W, both = c
    if t.minute not in M or t.hour not in Hh or t.month not in MO: return False
    dm, wm = t.day in D, (t.weekday() + 1) % 7 in W
    return (dm and wm) if both else (dm or wm)
def get(url):
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=30) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            if e.headers.get("x-ratelimit-remaining") == "0":  # primary limit: wait for the reset, don't return None
                time.sleep(max(1, int(e.headers.get("x-ratelimit-reset", time.time() + 60)) - time.time() + 2)); continue
            time.sleep(20 if e.code in (403, 429) else 2)
        except Exception: time.sleep(2)
def main(OUT):
    meta = json.load(open(os.path.join(OUT, "meta.json")))
    jobs = []
    for m in meta["repos"]:
        for f in m["files"]:
            t = open(os.path.join(OUT, m["full"].replace("/", "__"), ".github", "workflows", f["file"]), encoding="utf-8", errors="replace").read()
            if re.search(r"^\s*timezone\s*:", t, re.M): continue
            crons = [v.strip() for v in re.findall(r"^\s*-?\s*cron\s*:\s*['\"]?([^'\"#\n]+)", t, re.M)]
            try: cs = [(e, compile_(e)) for e in crons if len(e.split()) == 5]
            except Exception: continue
            if cs: jobs.append((m["full"], f["file"], cs))
    def one(job):
        full, fn, cs = job
        d = get(f"https://api.github.com/repos/{full}/actions/workflows/{urllib.parse.quote(fn)}/runs?event=schedule&per_page=100")
        res = []
        for r in (d or {}).get("workflow_runs", []):
            c = dt.datetime.fromisoformat(r["created_at"].replace("Z", "+00:00")).replace(tzinfo=None)
            t = c.replace(second=0, microsecond=0)
            for k in range(181):
                hit = [e for e, cc in cs if match(cc, t)]
                if hit: res.append({"created": r["created_at"], "nominal": t.isoformat() + "Z", "delay_s": (c - t).total_seconds(), "expr": hit[0],
                                    "conclusion": r.get("conclusion")}); break
                t -= dt.timedelta(minutes=1)
            else: res.append({"created": r["created_at"], "nominal": None, "delay_s": None, "expr": None, "conclusion": r.get("conclusion")})
        return {"repo": full, "file": fn, "crons": [e for e, _ in cs], "runs": res}
    out = []
    with cf.ThreadPoolExecutor(8) as ex:
        for x in ex.map(one, jobs): out.append(x)
    json.dump({"fetched": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "files": out}, open(os.path.join(OUT, "delays.json"), "w"))
    print(len(jobs), "files;", sum(len(x["runs"]) for x in out), "runs;", sum(1 for x in out for r in x["runs"] if r["nominal"] is None), "unattributed")

if __name__ == "__main__": main(sys.argv[1])

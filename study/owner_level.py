#!/usr/bin/env python3
"""Owner-level re-test of the org-vs-user split (critic, wake #22): files cluster by owner, so test one row per owner, and
check whether 'org' is just a marker for 'repo has non-scheduled Actions traffic' (push / pull_request / workflow_dispatch runs
in the window). fast = per-file median delay <= 30 min (same as gap_stats/owner_split).
Usage: GH_TOKEN=... python3 owner_level.py SMALL.json START END
Non-scheduled run counts are cached in SMALL.json under f["nonsched"] (3 REST calls/repo on first run)."""
import json, sys, os, math, time, urllib.request, statistics as st
from gap_stats import analyze, P
H = {"Authorization": "Bearer " + os.environ.get("GH_TOKEN", ""), "Accept": "application/vnd.github+json", "User-Agent": "cronscan-study"}
def total(url):
    for _ in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=H), timeout=30) as r: return json.loads(r.read())["total_count"]
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(30 if e.code in (403, 429) else 2)
        except Exception: time.sleep(2)
def fisher(a, b, c, d):  # two-sided Fisher exact on [[a,b],[c,d]]
    n, r1, c1 = a + b + c + d, a + b, a + c
    pr = lambda x: math.comb(r1, x) * math.comb(n - r1, c1 - x) / math.comb(n, c1)
    p0 = pr(a); return min(1.0, sum(pr(x) for x in range(max(0, c1 - (n - r1)), min(r1, c1) + 1) if pr(x) <= p0 * (1 + 1e-9)))
def cmh(strata):  # Mantel-Haenszel OR + continuity-corrected CMH test (1 df) over 2x2 strata [a,b,c,d]
    n = lambda t: sum(t)
    orr = sum(a*d/n(t) for t in strata for a,b,c,d in [t]) / sum(b*c/n(t) for t in strata for a,b,c,d in [t])
    O = sum(t[0] for t in strata); E = sum((a+b)*(a+c)/n(t) for t in strata for a,b,c,d in [t])
    V = sum((a+b)*(c+d)*(a+c)*(b+d)/(n(t)**2*(n(t)-1)) for t in strata for a,b,c,d in [t])
    x = (abs(O-E)-.5)**2/V; return orr, math.erfc(math.sqrt(x/2))
def table(name, rows, key):
    g = {}
    for r in rows: g.setdefault(key(r), [0, 0]); g[key(r)][0] += r["fast"]; g[key(r)][1] += 1
    ks = sorted(g); line = "  ".join(f"{k}: {g[k][0]}/{g[k][1]} fast ({100*g[k][0]/g[k][1]:.0f}%)" for k in ks)
    p = fisher(g[ks[0]][0], g[ks[0]][1] - g[ks[0]][0], g[ks[1]][0], g[ks[1]][1] - g[ks[1]][0]) if len(ks) == 2 else float("nan")
    print(f"{name:34} {line}  Fisher p={p:.4f}")
def main(path, start, end):
    d = json.load(open(path)); S, E = P(start), P(end)
    for f in d["files"]: f["runs"] = [r[0] for r in f.get("raw", [])]
    meta = {f["repo"]: f for f in d["files"]}
    res = [r for r in analyze(d["files"], S, E) if r["delays"]]
    rng = f"{start[:10]}..{end[:10]}"
    for r in res:
        f = meta[r["repo"]]
        if "nonsched" not in f:
            f["nonsched"] = {ev: total(f"https://api.github.com/repos/{r['repo']}/actions/runs?event={ev}&created={rng}&per_page=1")
                             for ev in ("push", "pull_request", "workflow_dispatch")}
    for f in d["files"]: f.pop("runs", None)
    json.dump(d, open(path, "w"))
    rows = [{"repo": r["repo"], "owner": r["repo"].split("/")[0], "otype": meta[r["repo"]]["owner_type"], "fast": st.median(r["delays"]) <= 30,
             "ns": sum(v or 0 for v in meta[r["repo"]]["nonsched"].values())} for r in res]
    print(f"{len(rows)} files, {len({r['owner'] for r in rows})} owners")
    table("per file: owner type", rows, lambda r: r["otype"])
    own = {}
    for r in rows: own.setdefault(r["owner"], []).append(r)
    orows = [{"otype": v[0]["otype"], "fast": sum(x["fast"] for x in v) * 2 > len(v), "ns": max(x["ns"] for x in v) > 0} for v in own.values()]
    mult = sorted(((k, len(v), sum(x["fast"] for x in v)) for k, v in own.items() if len(v) > 1), key=lambda x: -x[1])
    print(f"owners with >1 file: {len(mult)} (max {mult[0][1] if mult else 1} files)")
    table("per owner (majority fast)", orows, lambda r: r["otype"])
    table("per file: non-scheduled runs?", rows, lambda r: "any" if r["ns"] else "none")
    for t in ("Organization", "User"):
        table(f"  {t} only: non-sched?", [r for r in rows if r["otype"] == t], lambda r: "any" if r["ns"] else "none")
    for ns in ("any", "none"):
        table(f"  non-sched={ns}: owner type", [r for r in rows if ("any" if r["ns"] else "none") == ns], lambda r: r["otype"])
    st_ = []
    for ns in (True, False):
        sub = [r for r in rows if bool(r["ns"]) == ns]
        o, u = [r for r in sub if r["otype"] == "Organization"], [r for r in sub if r["otype"] == "User"]
        st_.append([sum(r["fast"] for r in o), sum(not r["fast"] for r in o), sum(r["fast"] for r in u), sum(not r["fast"] for r in u)])
    orr, p = cmh(st_); print(f"owner type, stratified by non-sched traffic: MH odds ratio {orr:.2f}, CMH p={p:.4f}")
if __name__ == "__main__": main(*sys.argv[1:])

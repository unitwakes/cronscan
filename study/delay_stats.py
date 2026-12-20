#!/usr/bin/env python3
"""Stats over delays.json. Usage: python3 delay_stats.py OUTDIR"""
import json, os, sys, statistics as st, datetime as dt, collections as C
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OUT = sys.argv[1]; D = json.load(open(os.path.join(OUT, "delays.json")))
def sparse(e):  # one minute value, explicit hours (no * or step): at most a few fires a day, attribution unambiguous
    mi, ho = e.split()[:2]
    return mi.isdigit() and "*" not in ho and "/" not in ho and "-" not in ho and len(ho.split(",")) <= 4
def q(xs, p): xs = sorted(xs); return xs[min(len(xs) - 1, int(p * len(xs)))]
def row(name, xs, nrepo):
    m = [x / 60 for x in xs]
    print(f"{name:34} runs {len(m):6}  repos {nrepo:3}  median {st.median(m):5.1f}m  p90 {q(m,.9):5.1f}m  p99 {q(m,.99):6.1f}m  >30m {sum(x>30 for x in m)/len(m):5.1%}  >60m {sum(x>60 for x in m)/len(m):5.1%}")
runs = [(f["repo"], r) for f in D["files"] for r in f["runs"] if r["expr"] and sparse(r["expr"])]
print("fetched", D["fetched"], "| sparse-schedule runs:", len(runs), "of", sum(len(f["runs"]) for f in D["files"]))
since = min(r["nominal"] for _, r in runs); print("oldest nominal", since)
groups = C.defaultdict(list); reps = C.defaultdict(set)
for repo, r in runs:
    n = dt.datetime.fromisoformat(r["nominal"][:-1]); g = []
    g.append("minute 0" if n.minute == 0 else "minute 1-59")
    if n.minute == 0 and n.hour == 0: g.append("  00:00 UTC")
    elif n.minute == 0: g.append("  :00, other hours")
    if n.minute == 30: g.append("minute 30")
    if n.minute in (15, 45): g.append("minute 15/45")
    if n.minute % 5 and n.minute % 15: g.append("odd minutes (not 5/15/30-ish)") if n.minute % 5 else None
    if n.minute % 5: g.append("minute not a multiple of 5")
    for k in g: groups[k].append(r["delay_s"]); reps[k].add(repo)
for k in ["minute 0", "  00:00 UTC", "  :00, other hours", "minute 30", "minute 15/45", "minute 1-59", "minute not a multiple of 5"]:
    if groups[k]: row(k, groups[k], len(reps[k]))
# per-minute-of-hour medians
pm = C.defaultdict(list)
for _, r in runs: pm[int(r["nominal"][14:16])].append(r["delay_s"] / 60)
print("median delay by minute (runs>=200):", [(m, round(st.median(v), 1), len(v)) for m, v in sorted(pm.items()) if len(v) >= 200])
# per hour of day for minute-0 runs
ph = C.defaultdict(list)
for _, r in runs:
    if r["nominal"][14:16] == "00": ph[int(r["nominal"][11:13])].append(r["delay_s"] / 60)
print("minute-0 median delay by UTC hour:", [(h, round(st.median(v), 1), len(v)) for h, v in sorted(ph.items())])
# by month (is it getting worse?)
mo = C.defaultdict(lambda: [[], []])
for _, r in runs: mo[r["nominal"][:7]][r["nominal"][14:16] == "00"].append(r["delay_s"] / 60)
print("by month (median other / median :00, counts):", [(k, round(st.median(a), 1) if a else None, round(st.median(b), 1) if b else None, len(a), len(b)) for k, (a, b) in sorted(mo.items()) if k >= "2026-06"])

# --- robust cut: runs after the file's last cron-line edit, last 30 days, per-file medians ---
import re
blame = json.load(open(os.path.join(OUT, "blame.json")))
def since(repo, fn):
    t = open(os.path.join(OUT, repo.replace("/", "__"), ".github", "workflows", fn), encoding="utf-8", errors="replace").read().split("\n")
    ds = []
    for i, l in enumerate(t, 1):
        if re.match(r"\s*-?\s*cron\s*:", l):
            for a, b, d in blame.get(repo + "/" + fn) or []:
                if a <= i <= b: ds.append(d)
    return max(ds) if ds else "9999"
cut = (dt.datetime.fromisoformat(D["fetched"][:-1]) - dt.timedelta(days=30)).isoformat()
clean = []; files = C.defaultdict(list)
for f in D["files"]:
    s0 = max(since(f["repo"], f["file"]), cut)
    for r in f["runs"]:
        if r["expr"] and sparse(r["expr"]) and r["created"] > s0:
            clean.append((f["repo"], r)); files[(f["repo"], f["file"], r["nominal"][14:16] == "00", r["nominal"][11:16] == "00:00")].append(r["delay_s"] / 60)
print("\nCLEAN (after last cron edit, last 30 days):", len(clean), "runs in", len({k[:2] for k in files}), "files")
for lab, sel in [("minute 0", lambda r: r["nominal"][14:16] == "00"), ("  00:00 UTC", lambda r: r["nominal"][11:16] == "00:00"),
                 ("  :00 other hours", lambda r: r["nominal"][14:16] == "00" and r["nominal"][11:13] != "00"), ("minute 1-59", lambda r: r["nominal"][14:16] != "00"),
                 ("minute not a multiple of 5", lambda r: int(r["nominal"][14:16]) % 5 != 0)]:
    xs = [r["delay_s"] for _, r in clean if sel(r)]; row(lab, xs, len({rp for rp, r in clean if sel(r)}))
fm = lambda z, mid=None: [st.median(v) for k, v in files.items() if k[2] == z and (mid is None or k[3] == mid)]
for lab, v in [("file medians, minute 0", fm(True)), ("file medians, 00:00", fm(True, True)), ("file medians, :00 other", fm(True, False)), ("file medians, 1-59", fm(False))]:
    print(f"{lab:26} files {len(v):4}  median of medians {st.median(v):5.1f}m  p75 {q(v,.75):5.1f}m  share of files with median >15m {sum(x>15 for x in v)/len(v):5.1%}")

# --- dropped runs: expected fires in the window with no run attributed to them ---
from delay import compile_, match  # safe: delay.py only fetches under __main__? (see guard)
end = dt.datetime.fromisoformat(D["fetched"][:-1]) - dt.timedelta(hours=4)
miss = C.Counter(); exp = C.Counter(); got = C.Counter(); nfiles = C.Counter()
for f in D["files"]:
    if not f["runs"] or not all(sparse(e) for e in f["crons"]): continue
    start = dt.datetime.fromisoformat(max(since(f["repo"], f["file"]), cut)[:19])
    if len(f["runs"]) >= 100 and min(r["created"] for r in f["runs"]) > start.isoformat(): continue  # window not fully covered
    if not any(r["created"] > start.isoformat() for r in f["runs"]): continue  # no runs at all: disabled, skip
    cs = [compile_(e) for e in f["crons"]]
    seen = {r["nominal"][:16] for r in f["runs"] if r["nominal"]}
    t = start.replace(second=0, microsecond=0) + dt.timedelta(minutes=1); used = set()
    while t <= end:
        if any(match(c, t) for c in cs):
            k = "00:00" if (t.hour, t.minute) == (0, 0) else (":00" if t.minute == 0 else "1-59")
            exp[k] += 1; ok = t.isoformat()[:16] in seen; got[k] += ok
            if not ok: miss[(f["repo"], f["file"], k)] += 1
        t += dt.timedelta(minutes=1)
for k in ["00:00", ":00", "1-59"]:
    print(f"dropped, nominal {k:6}: expected {exp[k]:5}  ran {got[k]:5}  missing {exp[k]-got[k]:4} ({(exp[k]-got[k])/max(1,exp[k]):.2%})")
for k in ["00:00", ":00", "1-59"]:
    m = sorted(((v, a) for a, v in miss.items() if a[2] == k), reverse=True)
    print(f"  {k}: missing spread over {len(m)} files; top 5 files = {sum(v for v,_ in m[:5])}:", [(a[0], a[1], v) for v, a in m[:5]])

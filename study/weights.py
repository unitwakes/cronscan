#!/usr/bin/env python3
"""Second re-cut: run-weighted minute-0 share, sub-hourly breakdown, files with real cron lines, unquoted values.
Usage: python3 weights.py OUTDIR (after analyze.py). Year counted: 2027, UTC (zones ignored: run counts barely change)."""
import json, os, re, sys, datetime as dt, collections as C
OUT = sys.argv[1]; rows = json.load(open(os.path.join(OUT, "rows.json")))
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
    return {7 if False else (0 if (hi == 7 and x == 7) else x) for x in out}
def runs(expr):
    mi, ho, dom, mo, dow = expr.split()
    M, H, D, MO, W = field(mi, 0, 59), field(ho, 0, 23), field(dom, 1, 31), field(mo, 1, 12, MON), field(dow, 0, 7, NAMES)
    days = 0; d = dt.date(2027, 1, 1)
    while d.year == 2027:
        wd = (d.weekday() + 1) % 7
        dm, wm = d.day in D, wd in W
        ok = (dm and wm) if (dom.startswith("*") or dow.startswith("*")) else (dm or wm)
        if d.month in MO and ok: days += 1
        d += dt.timedelta(1)
    return days * len(H) * len(M), days * len(H) * (0 in M)
tot = z = 0; bad = []
for r in rows:
    try: a, b = runs(r["expr"]); r["runs"], r["runs0"] = a, b; tot += a; z += b
    except Exception: bad.append(r["expr"])
print(f"runs/year {tot:,}; at minute 0 {z:,} ({z/tot:.1%}); unparsed {bad}")
lim = [r for r in rows if r.get("runs", 0) <= 365 * 24]  # hourly or rarer
t2 = sum(r["runs"] for r in lim); z2 = sum(r["runs0"] for r in lim)
print(f"excluding sub-hourly lines: runs {t2:,}, minute 0 {z2:,} ({z2/t2:.1%})")
mid = sum(1 for r in rows for _ in [0] if r["expr"].split()[:2] == ["0", "0"])
print("lines with minute 0 AND hour 0:", mid)
daily_mid = sum(r["runs"] for r in rows if r["expr"].split()[0] == "0" and "0" in r["expr"].split()[1].split(","))
sub = [r for r in rows if r.get("runs", 0) > 365 * 24]
print(f"sub-hourly lines {len(sub)}:", C.Counter(r['expr'].split()[0] for r in sub).most_common())
print(f"sub-hourly share of all runs: {sum(r['runs'] for r in sub)/tot:.1%}")
# files: mention 'schedule' vs have a cron line
meta = json.load(open(os.path.join(OUT, "meta.json")))
files = [(m["full"], f["file"]) for m in meta["repos"] for f in m["files"]]
withcron = {(r["repo"], r.get("file")) for r in rows}
cronfiles = 0; unq = C.Counter()
for full, fn in files:
    t = open(os.path.join(OUT, full.replace("/", "__"), ".github", "workflows", fn), encoding="utf-8", errors="replace").read()
    ls = re.findall(r"^\s*-?\s*cron\s*:\s*(.*)$", t, re.M)
    if ls: cronfiles += 1
    for v in ls:
        v = v.split(" #")[0].strip()
        if v and v[0] not in "'\"": unq["star" if v[0] == "*" else "other"] += 1
print(f"files mentioning 'schedule' {len(files)}; with a cron: line {cronfiles}; repos with a cron line {len({r['repo'] for r in rows})} of {sum(1 for m in meta['repos'] if m['files'])} mentioning")
print("unquoted cron values:", dict(unq))
# load per minute-of-hour (runs/year landing on each minute 0..59), and per minute-of-day
per = C.Counter(); perday = C.Counter()
for r in rows:
    mi, ho, dom, mo, dow = r["expr"].split()
    M, H = field(mi, 0, 59), field(ho, 0, 23); n = r["runs"] / (len(M) * len(H))  # days matched
    for m in M:
        per[m] += n * len(H)
        for h in H: perday[(h, m)] += n
avg = tot / 60
print("busiest minutes of the hour (x average):", [(m, round(v / avg, 1)) for m, v in per.most_common(6)])
avgd = tot / 1440
print("busiest minutes of the day (x average):", [(f"{h:02}:{m:02}", round(v / avgd, 1)) for (h, m), v in perday.most_common(6)])
iv = C.Counter()
for r in sub:
    k = round(365 * 24 * 60 / r["runs"]) if r["runs"] else 0; iv[f"~{k} min avg" if k else "?"] += 1
print("sub-hourly by average interval:", sorted(iv.items(), key=lambda x: int(x[0][1:].split()[0])))

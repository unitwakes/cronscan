#!/usr/bin/env python3
"""Re-cut of the top-500 study. Usage: python3 analyze.py OUTDIR  (needs meta.json, blame.json; runs cronscan per repo)"""
import json, os, re, subprocess, sys, statistics as st, collections as C
OUT = sys.argv[1]; CUT = "2026-03-01"
CS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "bin", "cronscan.mjs")
meta = json.load(open(os.path.join(OUT, "meta.json"))); blame = json.load(open(os.path.join(OUT, "blame.json")))

def has_min0(expr):
    # same definition as the original post: a literal 0 in the minute field (not */N, not *)
    return "0" in expr.split()[0].split(",")
def bdate(key, line):
    for a, b, d in blame.get(key) or []:
        if a <= line <= b: return d
rows = []
for m in meta["repos"]:
    if not m["files"]: continue
    d = os.path.join(OUT, m["full"].replace("/", "__"))
    j = json.loads(subprocess.run(["node", CS, d, "--json"], capture_output=True, text=True).stdout)
    for s in j["schedules"]:
        if s["platform"] != "GitHub Actions": continue
        fn = os.path.basename(s["file"]); key = m["full"] + "/" + fn
        lines = open(os.path.join(d, s["file"]), encoding="utf-8", errors="replace").read().split("\n")
        dates = [bdate(key, s["line"])]
        tzline = None
        for k in range(s["line"], min(s["line"] + 4, len(lines))):  # timezone: sits right after its cron
            if re.match(r"\s*timezone\s*:", lines[k]): tzline = k + 1; dates.append(bdate(key, k + 1)); break
            if re.match(r"\s*-\s*cron\s*:", lines[k]): break
        rows.append({"repo": m["full"], "rank": m["rank"], "expr": s["expression"], "zone": s["zone"], "tz": tzline is not None,
                     "min0": has_min0(s["expression"]), "date": max([x for x in dates if x] or [""]), "cron_date": dates[0] or ""})
json.dump(rows, open(os.path.join(OUT, "rows.json"), "w"), indent=0)
N = len(rows); repos = C.defaultdict(list)
for r in rows: repos[r["repo"]].append(r)
print(f"lines {N}, repos {len(repos)}")
m0 = sum(r["min0"] for r in rows); print(f"minute-0 lines {m0} ({m0/N:.1%})")
any0 = sum(any(r["min0"] for r in v) for v in repos.values())
shares = [sum(r["min0"] for r in v) / len(v) for v in repos.values()]
print(f"repos with >=1 minute-0 line: {any0}/{len(repos)} ({any0/len(repos):.1%}); repos ALL minute-0: {sum(s==1 for s in shares)}; none: {sum(s==0 for s in shares)}")
print(f"median repo minute-0 share {st.median(shares):.1%}, mean {st.mean(shares):.1%}")
big = sorted(repos.items(), key=lambda kv: -len(kv[1]))
for k in (1, 5, 10):
    top = big[:k]; n = sum(len(v) for _, v in top); z = sum(r["min0"] for _, v in top for r in v)
    rest = [r for _, v in big[k:] for r in v]
    print(f"top {k} repos by line count: {n} lines ({n/N:.1%}), {z} minute-0; rest: {sum(r['min0'] for r in rest)}/{len(rest)} ({sum(r['min0'] for r in rest)/len(rest):.1%})")
print("biggest:", [(k, len(v), sum(r['min0'] for r in v)) for k, v in big[:10]])
one = [v for v in repos.values() if len(v) == 1]
print(f"single-schedule repos {len(one)}, minute-0 {sum(v[0]['min0'] for v in one)}")
print("median lines/repo", st.median(len(v) for v in repos.values()))
# timezone adoption by when the schedule was last edited
tz = [r for r in rows if r["tz"]]
print(f"\ntimezone lines {len(tz)} ({len(tz)/N:.1%}) in {len({r['repo'] for r in tz})} repos; earliest edit {min(r['date'] for r in tz) if tz else '-'}")
new = [r for r in rows if r["date"] >= CUT]; old = [r for r in rows if r["date"] and r["date"] < CUT]
print(f"schedules last edited since {CUT}: {len(new)} ({len(new)/N:.1%}); with timezone: {sum(r['tz'] for r in new)} ({sum(r['tz'] for r in new)/max(1,len(new)):.1%})")
print(f"  ...in {len({r['repo'] for r in new})} repos; repos with a new schedule that used tz: {len({r['repo'] for r in new if r['tz']})}")
print(f"schedules older: {len(old)}, with tz {sum(r['tz'] for r in old)}; unknown date {N-len(new)-len(old)}")
nu = [r for r in new if not r["tz"]]
print(f"new non-tz: minute-0 {sum(r['min0'] for r in nu)}/{len(nu)}; new non-tz at 'local-looking' hours?")
bymonth = C.Counter(r["date"][:7] for r in rows if r["date"]); bym_tz = C.Counter(r["date"][:7] for r in tz)
print("edits by month since 2026-01:", [(k, bymonth[k], bym_tz[k]) for k in sorted(bymonth) if k >= "2026-01"])
print("tz zones:", C.Counter(r["zone"] for r in tz).most_common())
print("tz repos:", sorted({r['repo'] for r in tz}))

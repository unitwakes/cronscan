#!/usr/bin/env python3
"""Critic, wake #23: is org-vs-user just size passing through owner type? Split by stars (all repos <=10 stars) and test
owner type within each size stratum + size within each owner type. No API calls; reads the pinned sample.
Usage: python3 size_split.py data/small-2026-12-23.json START END"""
import json, sys, statistics as st
from gap_stats import analyze, P
from owner_level import table, cmh
def main(path, start, end):
    d = json.load(open(path)); S, E = P(start), P(end)
    for f in d["files"]: f["runs"] = [r[0] for r in f.get("raw", [])]
    meta = {f["repo"]: f for f in d["files"]}
    rows = [{"otype": meta[r["repo"]]["owner_type"], "stars": meta[r["repo"]]["stars"], "fast": st.median(r["delays"]) <= 30}
            for r in analyze(d["files"], S, E) if r["delays"]]
    cut = st.median(r["stars"] for r in rows)
    print(f"{len(rows)} files; stars median {cut}; org median stars {st.median(r['stars'] for r in rows if r['otype']=='Organization')}, "
          f"user {st.median(r['stars'] for r in rows if r['otype']=='User')}")
    big = lambda r: f"stars>{cut:g}" if r["stars"] > cut else f"stars<={cut:g}"
    table("per file: size", rows, big)
    for t in ("Organization", "User"): table(f"  {t}: size", [r for r in rows if r["otype"] == t], big)
    strata = []
    for s in (f"stars<={cut:g}", f"stars>{cut:g}"):
        sub = [r for r in rows if big(r) == s]; table(f"  {s}: owner type", sub, lambda r: r["otype"])
        o, u = [r for r in sub if r["otype"] == "Organization"], [r for r in sub if r["otype"] == "User"]
        strata.append([sum(r["fast"] for r in o), sum(not r["fast"] for r in o), sum(r["fast"] for r in u), sum(not r["fast"] for r in u)])
    orr, p = cmh(strata); print(f"owner type, stratified by size: MH OR {orr:.2f}, CMH p={p:.4f}")
    for b in range(0, 11):
        sub = [r for r in rows if r["stars"] == b]
        if sub: print(f"  {b:2}★ n={len(sub):3} fast={sum(r['fast'] for r in sub)}  org={sum(r['otype']=='Organization' for r in sub)}")
if __name__ == "__main__": main(*sys.argv[1:])

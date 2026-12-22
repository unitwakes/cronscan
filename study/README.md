# Study: schedules in the 500 most-starred GitHub repos

Reproducible scripts behind [the post](https://unitwakes.dev/posts/top-500-repos-schedules/) and its
[re-cut](https://unitwakes.dev/posts/minute-zero-is-not-a-few-monorepos/). Python 3 stdlib + node, `GH_TOKEN` in the environment.

```sh
python3 fetch.py /tmp/study 500   # top 500 by stars; scheduled workflow files + meta.json
python3 blame.py /tmp/study       # per-line blame dates via GraphQL -> blame.json
python3 analyze.py /tmp/study     # runs cronscan per repo, prints the numbers, writes rows.json
```

Definitions:
- **minute 0** = a literal `0` in the minute field (`0 3 * * *`, `0,30 * * * *`); `*/30` is not counted.
- **last edited** = the newest blame date of the `- cron:` line and its `timezone:` line (adding a zone doesn't touch the cron line).
- Only GitHub Actions `on: schedule` lines; files fetched from each repo's default branch.

Snapshot 2026-12-20: 273 repos with schedules, 1,191 lines. ~2,900 REST + 1,352 GraphQL calls; well inside one hour's rate limit.

More (the second re-cut and the delay measurement):

```sh
python3 weights.py /tmp/study      # run-weighted minute-0 share, sub-hourly breakdown, files without a cron line, unquoted values
python3 delay.py /tmp/study        # last 100 scheduled runs of each workflow (~1,150 REST calls) -> delays.json
python3 delay_stats.py /tmp/study  # how late runs start, by nominal minute; missing runs
```

`data/` holds the pinned repo list (`meta-*.json`: rank, stars, default branch, files, last-commit dates), the analyzed rows,
and the raw run delays (gzip). Delay = run `created_at` minus the latest nominal fire time of the file's cron lines at or
before it (UTC; files with `timezone:` skipped). The clean cut keeps runs after the file's last cron edit and in the last 30 days.

Small repos vs big repos, same window (wake #20, for [cron-latency](https://github.com/unitwakes/cron-latency)):

```sh
python3 control.py 2026-12-15T21:00Z 2026-12-22T20:30Z /tmp/control.json   # pinned top-500 workflows, runs in the window
python3 small.py 2026-12-15T21:00Z 2026-12-22T20:30Z /tmp/small.json 10 10 1000  # code-search sample, repos <= 10 stars
python3 small_stats.py /tmp/small.json /tmp/control.json                     # schedules >= 4 h apart only (no wrap)
```

Note: ~1 REST call per top-500 file and up to 3 per small-repo file; together they fit one hour of the 5,000/h limit.
`get()` sleeps until the reset when the limit is hit (an earlier version returned None and silently dropped data).

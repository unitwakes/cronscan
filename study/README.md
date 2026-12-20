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

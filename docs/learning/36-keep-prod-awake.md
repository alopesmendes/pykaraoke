# 36: Keep prod awake

*What to learn from keeping a free Render service awake, and choosing who calls it. Milestone 3.*

**Shipped:** cron-job.org calls prod every 10 minutes from 08:00 to 01:00; the `uptime.yml` workflow is removed
**Files:** `.github/workflows/uptime.yml` (deleted), `tests/test_ci_workflow.py`, `docs/SETUP.md`, `docs/CI-CD.md`

---

## Concepts

- **Cold start**: a sleeping service has to start its container, run `migrate` and start gunicorn before
  it answers. The first visitor pays for all of it.
- **Best-effort scheduler**: GitHub may delay or drop a scheduled run. That suits a weekly backup, not a
  call that must come every 15 minutes.
- **Shared budget**: 750 free hours belong to the workspace, not to each service. Keeping one site awake
  takes hours from the other.
- **Liveness endpoint**: `/health/` touches nothing, so calling it often wakes Render but not Neon.

## Docs to read

- [ ] [Render: free web services](https://render.com/docs/free). Spin-down, and what happens at 750 hours
- [ ] [GitHub Actions: the `schedule` event](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). Why runs are late or dropped

## Hands-on

- [ ] Open the job's history on cron-job.org and compare the gap between calls with `gh run list --workflow backup.yml`
- [ ] Time dev when it sleeps, then again: `curl -s -o /dev/null -w '%{time_total}\n' https://pykaraoke-dev.onrender.com/health/`
- [ ] Read the deleted workflow with `git show master:.github/workflows/uptime.yml`, and say which line never did what its comment claimed

## Quiz

1. Why does `*/10 0,8-23 * * *` keep prod awake until about 01:05, and not 01:00?
   <details><summary>Answer</summary>The last call is at 00:50, and Render waits 15 minutes without traffic before it sleeps.</details>
2. What happens to dev if prod uses up the 750 hours?
   <details><summary>Answer</summary>Render suspends both until the next month, because the hours are shared by the workspace.</details>
3. Why is `/robots.txt` a bad address to ping?
   <details><summary>Answer</summary>Render answers it itself while the service sleeps, so the ping succeeds and wakes nothing.</details>
4. What is no longer watched now that `uptime.yml` is gone?
   <details><summary>Answer</summary>Dev at any time, and prod between 01:00 and 08:00.</details>

## Gotchas hit

- **The "every 15 minutes" cron kept nothing awake** → GitHub ran it every 4 to 9 hours → use an outside scheduler for
  the keep-alive.
- **The uptime check failed although the site was fine** → Render can answer 429 while a service wakes, for longer than
  the retries lasted → the workflow is gone, and cron-job.org keeps prod from sleeping in the day.

## Still unclear

- Why Render sends 429 on some wake-ups and not others. Render does not document it.

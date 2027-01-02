# Learning checklists

*What to actually learn from each feature, so shipping code and understanding it are the same act.*

This project exists to learn Python and Django. Code that works but taught nothing is a failed
feature. Every feature gets one file here.

## How to use them

1. When a feature or milestone chunk is done, run **`/learning-checklist`**. It reads what actually
   changed. Including the mistakes. And writes or updates the file.
2. Work through **Hands-on** yourself, without Claude. That is the whole point.
3. Answer the **Quiz** from memory before opening the `<details>`. A question you cannot answer is
   a concept you have not learned yet, however green the tests are.
4. Tick your own boxes. Claude never ticks them for you.

## Index

| #  | Checklist                                                   | Milestone | Status      |
|----|-------------------------------------------------------------|-----------|-------------|
| 00 | [Foundation & infrastructure](00-milestone-0-foundation.md) | 0         | done        |
| 01 | [Settings split by environment](01-settings-split.md)       | 1         | done        |
| 02 | [Base template and template directory](02-base-template.md) | 1         | done        |
| 03 | [i18n setup: fr default, ja secondary](03-i18n-setup.md)    | 1         | done        |
| 04 | [Wire PostgreSQL via DATABASE_URL](04-postgres-database-url.md) | 0     | done        |
| 05 | [Milestone 1 close-out: an empty app that boots](05-milestone-1-architecture.md) | 1 | done        |
| 06 | [Static files pipeline via WhiteNoise](06-static-files-whitenoise.md) | 1 | done        |
| 07 | [Test tooling: factories, shared fixtures, db access](07-test-tooling.md) | 1 | done        |
| 08 | [The service layer files: services, exceptions, managers](08-service-layer-files.md) | 1 | done        |
| 09 | [Spec-driven GitHub setup: templates, labels, draft PRs](09-spec-driven-github-setup.md) | 1 | done        |
| 10 | [Trimming the Claude setup, test env isolation](10-claude-setup-refactor.md) | 1 | done        |
| 11 | [Guided feature skill with levels and a final verify](11-guided-feature-skill.md) | 1 | done        |
| 12 | [One CI pipeline with chained stages](12-ci-pipeline.md)    | 1         | done        |
| 14 | [Karaoke participation: events, placement, roster](14-karaoke-participation.md) | 2 | done |
| 15 | [Event playlist: time budget, duplicates, duets](15-event-playlist.md) | 3 | done |
| 16 | [Backend prerequisites for the frontend](16-frontend-backend-prerequisites.md) | 3 | done |
| 17 | [Static frontend: ES modules, CORS, tokens](17-static-frontend.md) | 3 | done |
| 18 | [Ports and adapters: one thing per file](18-hexagonal-layout.md) | 3 | todo |
| 19 | [Remove Spotify: data migration, YouTube only](19-remove-spotify.md) | 3 | todo |
| 20 | [Event defaults and limits: clock as input, zoneinfo, reset](20-event-defaults-and-limits.md) | 3 | todo |
| 21 | [Admin users dashboard: paging, Exists filters, deleting a user](21-admin-users-dashboard.md) | 3 | todo |
| 22 | [Neon and the weekly encrypted backup: pipefail, age, least privilege](22-neon-and-weekly-backup.md) | 3 | todo |
| 23 | [Account verification: counted tries, send after commit, the unverified wall, a blocking dialog](23-account-verification.md) | 3 | todo |
| 24 | [Production API base for the static site: host map, hasOwn, CORS](24-production-api-base.md) | 3 | todo |
| 25 | [Error pages for an API that cannot answer: timeouts, retries, no sign-out on outage](25-error-pages-outages.md) | 3 | todo |
| 26 | [Production error logs: Django's default logging, a custom formatter, no personal data](26-production-error-logs.md) | 3 | todo |
| 27 | [CI reads its settings from the repository, not from the file](27-ci-settings-from-repository.md) | 3 | todo |
| 28 | [Role claim and token version: stateless tokens that can still be revoked](28-role-claim-token-version.md) | 3 | done |
| 29 | [Password reset: hashed one-time links, a fragment, a row lock, send before save](29-password-reset.md) | 2 | todo |
| 31 | [Playing a song's YouTube video from its row: a DOM-free controller, an injected driver, no bundler](31-song-audio-playback.md) | 3 | todo |
| 32 | [Admin changes an event's capacity: entity invariant vs rule, QuerySet.update, row lock](32-admin-event-capacity.md) | 3 | todo |
| 33 | [Placement races: lock first, read again, one lock order, a two-connection test](33-placement-races.md) | 3 | todo |
| 34 | [Sheet live sync: a shared secret header, and who is refused where](34-sheet-live-sync.md) | 3 | todo |
| 35 | [Sheet reset: a flag that removes what is no longer in the list](35-sheet-reset-replace.md) | 3 | todo |
| 36 | [Keep prod awake: a scheduler and a shared budget](36-keep-prod-awake.md) | 3 | todo |
| 37 | [Saved data first: a cache, a gate and a race](37-saved-data-first.md) | 3 | todo |
| 38 | [The outbox: send it once, later](38-outbox.md) | 3 | todo |
| 39 | [Third-party scripts: load them when asked](39-youtube-on-play.md) | 3 | todo |
| 40 | [The first real request wakes the server: content blockers, idempotent requests, a shared promise](40-first-request-wakes-the-server.md) | 3 | todo |

New entries are appended here by `/learning-checklist`.

## Conventions

- Filename: `NN-<slug>.md`, two-digit prefix, in the order the work happened.
- Under 100 lines. A checklist nobody finishes teaches nothing.
- Specific to this repo. "Learn about forms" is useless; "why `clean_pseudo` strips before
  measuring length" is not.
- **Honest about gaps.** If Claude wrote something you did not follow, that belongs in the
  checklist, not hidden.

## See also

- Template: [TEMPLATE.md](TEMPLATE.md)
- The skill that generates these: `.claude/skills/learning-checklist/SKILL.md`
- Where this step sits in the loop: [../AI-WORKFLOW.md](../AI-WORKFLOW.md)

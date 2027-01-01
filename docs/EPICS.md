# Epics

*The roadmap as checkable work. One epic per milestone.*

Legend: `[ ]` todo · `[~]` in progress · `[x]` done

---

## Milestone 0: Foundation & infrastructure

**Goal:** the repo can be worked in. Documented, linted, tested, and wired to an AI workflow.
**Done when:** `make check` is green and a new feature can start without touching infrastructure.

### 0.1 Documentation & templates
- [x] `docs/ARCHITECTURE.md`. Request flow, layout, ports and adapters
- [x] `docs/DATABASE.md`. ER diagram, models, retention
- [x] `docs/API.md`. Routes, payloads, status codes
- [x] `docs/SECURITY.md`. Access, PII, purge, secrets
- [x] `docs/EPICS.md`. This file
- [x] `docs/learning/`. Template, index, milestone 0 checklist
- [x] `.github/ISSUE_TEMPLATE/` + `pull_request_template.md`
- [x] `README.md`, `CONTRIBUTING.md`, `CHANGELOG.md`

### 0.3 AI workflow
- [x] `.claude/settings.json`. Permissions and format hook
- [x] 7 skills under `.claude/skills/`
- [x] 5 agents under `.claude/agents/` (8 until #47 removed three that no longer matched the code)
- [x] 3 commands under `.claude/commands/`
- [x] `CLAUDE.md`. The index
- [x] `docs/AI-WORKFLOW.md`. The guideline

### 0.2 CI/CD & tooling *(built in learning mode: quiz before each chunk)*
- [x] `pyproject.toml` + `uv.lock`
- [x] `settings.py` env wiring + `.env.example`
- [x] `tests/` smoke test + pytest config
- [x] `Makefile`, `.pre-commit-config.yaml`, `.gitignore`
- [x] `Dockerfile`, `docker-compose.yml`
- [x] CI workflow (`ci.yml`, one pipeline)
- [x] `deploy-dev.yml`, `deploy-prod.yml`
- [x] `docs/SETUP.md`, `docs/CI-CD.md`

**Milestone 0 complete.** `make check` is green; every workflow validates with `actionlint`; the
full gotcha list is in `docs/learning/00-milestone-0-foundation.md`.

---

## Milestone 1: Project architecture

**Goal:** the `karaoke` app exists with its layers in place and nothing in it yet.
**Done when:** an empty app boots, settings are split per environment, and the test tooling proves it.

- [x] `python manage.py startapp karaoke` (#3)
- [x] Settings split: `settings/base.py`, `dev.py`, `prod.py` (#4)
- [x] Wire PostgreSQL via `DATABASE_URL` (#5)
- [x] Create the layer files: `services.py`, `exceptions.py`, `managers.py` (#6). Replaced by the hexagonal layout (#47)
- [x] `templates/base.html` with content block, toaster region, modal container (#7). Removed in #47: the frontend is static
- [x] i18n setup: `LANGUAGE_CODE = "fr"`, `LANGUAGES = [fr, ja]`, `locale/` directory (#8)
- [x] Static files pipeline (WhiteNoise) (#9)
- [x] `tests/factories.py` scaffold + `conftest.py` fixtures (#10). Removed in #47: nothing used them
- [x] Deploy backend to Render, dev and prod, tag-driven CI/CD and Swagger (#26)
- [x] Spec-driven GitHub setup: issue and PR templates, labels (#22)
- [~] Databases on Neon instead of Render, with a weekly encrypted backup (#63)
- [ ] Restore the first real backup (#65)
- [x] Claude setup trimmed to what the project uses (#29)
- [x] `/guide` guided feature skill with a final verify (#30)
- [x] CI split into BUILD, LINT, TEST, ANALYSIS/SECURITY, DEPLOY (#31)
- [ ] Learning checklist for the milestone

---

## Milestone 2: Access & sign-up

**Goal:** a friend with the link can sign up and gets a confirmation.
**Done when:** the sign-up form writes a `Participant` and the waiting list behaves.

*Built with sign-in and a password instead of the link-based access in the first design (#28).
The routes are a JSON API, not HTML pages (see [API.md](API.md)).*

- [x] Models: `ParticipantModel`, `EventModel`, `ParticipationModel`, `BanModel` + constraints + migrations (#38)
- [x] Sign-up and sign-in with a password, JWT pair (#28)
- [x] Admin creates and deletes events; deletion only before the start (#38)
- [x] Sign-up with guests, own intent and guest count, own placement (#38)
- [x] Placement at the deadline: tier A before tier B, first come within a tier. Not-going promotes the next waiting person (#38)
- [x] Admin roster with guest counts, placement override, participant history (#38)
- [x] Admin bans: global or per event, lifted by unban. Banned participants refused on every request (#38)
- [x] Admin role on the server with `make_admin`; 404 for non-admins on admin routes (#38), 401 for signed-in non-admins (#74)
- [x] Scheduled placement command `place_due_events` (#38). Cron scheduling still to set up
- [ ] Refresh token route and token rotation (#28)
- [ ] Rate limiting on write routes (sign-up, sign-in, sign-up to events)
- [x] Account verification: a 6-digit code by email, or validation by an admin (#56). SMS is #58
- [x] Password reset: an admin accepts or refuses a request, then a one-time link is emailed, valid 30 minutes. Every session ends on reset (#59)
- [x] Remove the temporary `ping` endpoint (#47)
- [ ] Learning checklist for the milestone

---

## Milestone 3: Overviews & songs

**Goal:** everyone sees who is coming; the admin can manage the night.
**Done when:** both overview pages render in O(1) queries and cancellation promotes the waiting list.

- [x] `Song` and `DuetRequest` models + migration `0005_playlist` (#40)
- [ ] `karaoke:overview`. Participants, statuses, own row highlighted
- [ ] `karaoke:update_status` and `karaoke:cancel` + confirmation modal
- [ ] `services.cancel_participation()`. Promotes the oldest waiting participant, atomic
- [x] Playlist per event: add, change and remove own songs; time share from the event length; duplicates refused; duets; paginated (#40). Replaces the formset plan
- [ ] `karaoke:admin_overview`. Staff-only, cancel anyone
- [ ] `purge_expired_data` management command + scheduled run
- [ ] `django_assert_num_queries` tests on both overviews
- [ ] Accessibility pass on modal and toaster
- [x] Static frontend in `frontend/`: Material 3, French and Japanese, no build step (#43). See `docs/FRONTEND.md`
- [x] Admin users dashboard: paginated list with search and status filters per event, user detail with per-event placement and ban, global ban, deletion of users (#54)
- [x] Pages show the last known data while the server wakes up (#92)
- [x] Changes made while the server sleeps are saved and sent later (#93)
- [ ] Learning checklist for the milestone

---

## Working rules

- One issue per checkbox, one PR per issue, `feat/`, `fix/` or `chore/` branch.
- Every feature ends with a learning checklist. Run `/learning-checklist`.
- Every change to behaviour updates the doc that owns it (see the `docs-writing` skill).
- `/commit-push-pr` commits and pushes; `issue-orchestrator` opens the draft PR and marks it ready.
  Claude never merges. Merging is the human's move.

## See also

- The loop each feature runs through: [AI-WORKFLOW.md](AI-WORKFLOW.md)
- What already exists: [ARCHITECTURE.md](ARCHITECTURE.md)

# 27: CI reads its settings from the repository, not from the file

*What to learn from moving the CI environment values out of `ci.yml`. Milestone 3.*

**Shipped:** `ci.yml` reads the Django key, the JWT key and the allowed hosts from GitHub secrets and
variables, through one top-level `env:` block. The file holds no secret.
**Files:** `.github/workflows/ci.yml`, `tests/test_ci_workflow.py`, `docs/CI-CD.md`

---

## Concepts

- **Secrets vs variables (GitHub Actions)**: `${{ secrets.NAME }}` values are masked in logs and are
  not sent to pull requests from forks. `${{ vars.NAME }}` values are plain text, visible to anyone
  who can read the repo settings. Keys go in secrets; the host goes in a variable.
- **Workflow-level `env:` and inheritance**: a value set once at the top of the file reaches every
  step of every job. A step's own `env:` overrides it, which is why `DJANGO_SETTINGS_MODULE` stays
  on the steps that need `prod`. Read precedence: step, then job, then workflow.
- **django-environ in `pykaraoke/settings/base.py`**: `SECRET_KEY = env("DJANGO_SECRET_KEY")` has no
  default, so a missing variable fails at import time, not later on a request. That is why CI must
  always provide the three names.
- **`manage.py check --deploy`**: checks the security settings and the key's length and randomness
  (W009). The value CI now passes is the real key, so this check runs on the real thing.
- **Tests that read YAML as data**: `yaml.safe_load` turns `ci.yml` into a dict, so a test can assert
  "no step redefines `DJANGO_SECRET_KEY`" instead of grepping text. Only the literal-string check
  greps.

## Docs to read

- [ ] [Using secrets in GitHub Actions](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-secrets). Where secrets are read, and why fork pull requests get none.
- [ ] [Store values as variables](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-variables). Variables versus secrets, and the `vars` context.
- [ ] [Available contexts](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts). Which contexts a top-level `env:` may use.
- [ ] [Django: deployment checklist](https://docs.djangoproject.com/en/6.1/howto/deployment/checklist/). What `check --deploy` verifies and why.

## Hands-on

Do these in this repo, without Claude.

- [ ] Run `uv run pytest tests/test_ci_workflow.py -v`, then delete one of the three names from the top-level `env:` block and watch which test fails and why.
- [ ] Read `.github/workflows/ci.yml` top to bottom and list each step that receives `DJANGO_SECRET_KEY`, without grep.
- [ ] In `docs/CI-CD.md`, find the table of secret and variable names and explain, in one sentence each, why `ALLOWED_HOSTS` is not a secret.
- [ ] Create a throwaway key with `uv run python -c "import secrets; print(secrets.token_urlsafe(50))"` and check the length against W009.

## Quiz

Answer from memory. Open the answer only after committing to one.

1. A step sets `DJANGO_ALLOWED_HOSTS: "example.com"` and the top-level `env:` sets it to `${{ vars.DJANGO_ALLOWED_HOSTS }}`. Which value does the step see?
   <details><summary>Answer</summary>The step's own value, `example.com`. The closest `env:` wins.</details>
2. Why can't a fork's pull request run CI with the real `DJANGO_SECRET_KEY`?
   <details><summary>Answer</summary>GitHub does not send repository secrets to workflow runs of pull requests from forks, so the variable is empty and settings fail at import.</details>
3. What does `env("DJANGO_SECRET_KEY")` do when the variable is unset, and when does it fail?
   <details><summary>Answer</summary>It has no default, so it raises at settings import, before any request.</details>
4. Why is the host a variable and not a secret?
   <details><summary>Answer</summary>It is not sensitive: it is the public hostname, and anyone can see it in the deployed site.</details>

## Gotchas hit

- **The Tests checklist and the Requirements asked for the French comments "Mettre …" to be
  removed.** They were already gone on this branch, so nothing needed removing. Checked with grep
  before editing.
- **Nothing went wrong in the tests on the first try in a way worth recording.** The three new
  tests failed before the edit and passed after it, as the checklist required. No other gotcha was
  hit in this session.

## Still unclear

- Whether the secrets and variable exist in the repository settings. Until they do, CI cannot run
  the BUILD step and every job fails on `env("DJANGO_SECRET_KEY")`.
- Whether workflow-level `env:` accepts `secrets.*` on every GitHub runner version. The first real CI
  run on PR #76 is the check.
- Fork pull requests: they will fail CI now that the real key is needed. Decide whether that is
  acceptable for this repository.

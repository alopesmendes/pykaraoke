# 22: Neon and the weekly encrypted backup

*What to learn from hosting the database elsewhere and backing it up in public. Milestone 3.*

**Shipped:** `backup.yml` dumps, encrypts, test-restores and keeps the dev and prod databases every Sunday. Runbook for Neon and for a restore.
**Files:** `.github/workflows/backup.yml`, `tests/test_ci_workflow.py`, `docs/DATABASE.md`, `docs/SECURITY.md`

---

## Concepts

- **A dump is a program, not a copy**: `pg_dump --format=custom` writes the instructions to rebuild the database. `--no-owner --no-acl` leaves out who owned the tables, because Render's, Neon's and the local role names all differ.
- **`pipefail`**: in `pg_dump | age`, the shell reports only the last command. `age` happily encrypts nothing, so a failed dump would look green. `shell: bash` in a step turns `pipefail` on; a step without `shell:` does not have it.
- **A backup is proven by a restore**: every run restores its own encrypted file. `--single-transaction` makes that all or nothing, so a half-restored database cannot pass.
- **A GitHub environment scopes secrets**: a repository secret can be read by a workflow on any branch. The `backup` environment gives its secrets only to `master`.
- **Least privilege with `GRANT` and `ALTER DEFAULT PRIVILEGES`**: `GRANT SELECT ON ALL TABLES` covers the tables that exist now. The default privileges cover the ones future migrations create, but only those created by the role that ran the statement.
- **A service container**: `services: postgres` starts a database next to the job and destroys it after. Here it also lends its `pg_dump`.

## Docs to read

- [ ] [`pg_dump`](https://www.postgresql.org/docs/18/app-pgdump.html). The formats, and the notes on versions.
- [ ] [`ALTER DEFAULT PRIVILEGES`](https://www.postgresql.org/docs/18/sql-alterdefaultprivileges.html). Whose future tables it covers.
- [ ] [Workflow syntax: `shell`](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax). Which options each shell gets.
- [ ] [Neon: connection pooling](https://neon.com/docs/connect/connection-pooling). Why migrations and `pg_dump` need the direct connection.
- [ ] [Django: databases](https://docs.djangoproject.com/en/6.1/ref/databases/#postgresql-notes). Connections and transaction pooling.

## Hands-on

- [ ] In a terminal, run `bash -c 'false | cat; echo $?'`, then `bash -o pipefail -c 'false | cat; echo $?'`. Explain the two numbers.
- [ ] With `make db-up` running, dump your local database and read `pg_restore --list` on the file. Find `django_migrations`.
- [ ] Create a key with `age-keygen`, encrypt a text file, then try to open it with a second key. Read the error.
- [ ] Remove `shell: bash` from "Dump and encrypt" and run `uv run pytest tests/test_ci_workflow.py`. Which test fails?
- [ ] As `backup_reader` on Neon, try a `DELETE`. Read the error.

## Quiz

1. `pg_dump` fails on a wrong password in a step without `pipefail`. What colour is the step, and what is in the file?
   <details><summary>Answer</summary>Green. `age` is the last command and succeeds, so the file is a valid encryption of nothing.</details>
2. Why `secrets[matrix.url_secret]` and not `matrix.target == 'prod' && secrets.PROD || secrets.DEV`?
   <details><summary>Answer</summary>With the prod secret missing, the second form falls through to dev, and dev is saved under the name of prod. The first is empty, and the check step fails.</details>
3. Why does the `backup` environment have no reviewer when `production` does?
   <details><summary>Answer</summary>A job waits for its reviewer. A scheduled run on a Sunday night would never start.</details>
4. Neon moves to Postgres 19 and the workflow image stays at 18. What happens?
   <details><summary>Answer</summary>`pg_dump` refuses a server newer than itself, so the job fails.</details>
5. You delete a person today. When is their name gone from everywhere?
   <details><summary>Answer</summary>After 30 days, when the last backup made before the delete expires.</details>
6. After restoring an old backup, why change `JWT_SIGNING_KEY`?
   <details><summary>Answer</summary>The list of revoked refresh tokens goes back in time too, so a token revoked since the backup would work again.</details>

## Gotchas hit

- **The first plan moved the dev data** → nobody had asked whether it was worth keeping → it was test data, and half the plan went away. Ask before designing a migration.
- **The Neon project ran 18, the repo 17** → 18 is Neon's default → everything moved to 18. The Docker image of 18 also changed its data folder, so the old mount path would not have worked.
- **The rehearsal script hung for minutes** → `createdb` was waiting for a password on the terminal → `-w` (never prompt) makes it fail at once.
- **Docker Desktop was stuck** → its process ran but had no engine → the workflow's scripts were rehearsed against two local Postgres clusters, first on 17, then on 18. The real container, on Ubuntu, is first used after the merge.

## Still unclear

- `<(printf ...)` is process substitution: `age` gets a file path, and the key is never a real file. What does the path look like, and why does it not work in plain `sh`?
- `uptime.yml` picks its URL with `a && b || c`. What does it check if `UPTIME_URL_PROD` is missing?

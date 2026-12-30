"""Prove the CI and deploy workflows keep their shape: stages in order, deploys gated on CI,
least privilege.

Reads the workflow files as data, so a broken `needs:` chain, a widened token or a deploy that
skips CI fails here, not on a GitHub run. The stages themselves (uv, pytest, the Render hooks)
only run on GitHub.
"""

import re
import subprocess
import tomllib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"
COVERAGE_ACTION = "py-cov-action/python-coverage-comment-action"


def load(name: str) -> dict:
    return yaml.safe_load((WORKFLOWS / name).read_text())


def ci() -> dict:
    return load("ci.yml")


def needs_of(job: dict) -> list[str]:
    needs = job.get("needs", [])
    return [needs] if isinstance(needs, str) else needs


def steps_using(job: dict, prefix: str) -> list[dict]:
    return [s for s in job["steps"] if s.get("uses", "").startswith(prefix)]


# --- ci.yml -----------------------------------------------------------------------------


def test_ci_stages_chain_in_order() -> None:
    jobs = ci()["jobs"]

    assert needs_of(jobs["build"]) == []
    assert needs_of(jobs["lint"]) == ["build"]
    assert needs_of(jobs["test"]) == ["lint"]
    assert needs_of(jobs["analysis"]) == ["test"]


def test_pip_audit_runs_on_its_own_so_the_weekly_scan_survives_a_red_lint() -> None:
    workflow = ci()

    assert "needs" not in workflow["jobs"]["pip-audit"]
    assert workflow[True]["schedule"] == [{"cron": "0 6 * * 1"}]


def test_ci_has_no_deploy_and_no_manual_trigger() -> None:
    workflow = ci()

    assert "deploy" not in workflow["jobs"]
    assert "workflow_dispatch" not in workflow[True]


SETTINGS_NAMES = ("DJANGO_SECRET_KEY", "JWT_SIGNING_KEY", "DJANGO_ALLOWED_HOSTS")


def test_ci_reads_the_key_and_host_from_the_repository_settings() -> None:
    env = ci()["env"]

    assert env["DJANGO_SECRET_KEY"] == "${{ secrets.DJANGO_SECRET_KEY }}"
    assert env["JWT_SIGNING_KEY"] == "${{ secrets.JWT_SIGNING_KEY }}"
    assert env["DJANGO_ALLOWED_HOSTS"] == "${{ vars.DJANGO_ALLOWED_HOSTS }}"


def test_ci_holds_no_key_or_host_value_and_no_step_redefines_them() -> None:
    text = (WORKFLOWS / "ci.yml").read_text()

    assert "LoGfWyqNt1XvFHL13638FhEjHLTKcrUwIyqqAaT" not in text
    assert "5gs4-SRCHw5Q9e4kGgMuDks28_EPUAgKqpVvj9ij1IncnTQMyWKmir1P7sw67GZ-" not in text
    assert "example.com" not in text
    for name, job in ci()["jobs"].items():
        assert not set(SETTINGS_NAMES) & set(job.get("env", {})), name
        for step in job["steps"]:
            assert not set(SETTINGS_NAMES) & set(step.get("env", {})), name


def test_ci_settings_are_documented_with_where_to_set_them() -> None:
    text = (ROOT / "docs" / "CI-CD.md").read_text()

    for name in SETTINGS_NAMES:
        assert name in text, name
    assert "Settings → Secrets and variables → Actions" in text


def test_only_pull_requests_cancel_a_run_in_progress() -> None:
    concurrency = ci()["concurrency"]

    assert concurrency["cancel-in-progress"] == "${{ github.event_name == 'pull_request' }}"


def test_test_job_runs_project_code_with_read_only_token() -> None:
    test = ci()["jobs"]["test"]

    assert test["permissions"] == {"contents": "read"}
    assert steps_using(test, COVERAGE_ACTION) == []


def test_test_job_uploads_the_coverage_data_the_comment_jobs_read() -> None:
    upload = steps_using(ci()["jobs"]["test"], "actions/upload-artifact")

    assert len(upload) == 1
    assert upload[0]["with"]["include-hidden-files"] is True
    assert ".coverage" in upload[0]["with"]["path"]


def test_test_job_collects_static_files_before_pytest() -> None:
    # Prod settings use a manifest storage. pytest fails without the manifest, and BUILD's
    # collectstatic output is on a different runner, so TEST has to build its own.
    steps = ci()["jobs"]["test"]["steps"]
    names = [s.get("name", "") for s in steps]

    collect = names.index("Collect static files")
    run_tests = names.index("Run tests")
    assert collect < run_tests
    assert steps[collect]["env"]["DJANGO_SETTINGS_MODULE"] == "pykaraoke.settings.prod"


def test_only_the_badge_job_can_write_contents() -> None:
    jobs = ci()["jobs"]

    for name, job in jobs.items():
        writes = job.get("permissions", {}).get("contents") == "write"
        assert writes == (name == "coverage-badge"), name


def test_pr_coverage_job_posts_the_comment_without_contents_write() -> None:
    job = ci()["jobs"]["coverage-pr"]

    assert job["permissions"] == {"contents": "read", "pull-requests": "write"}
    assert "pull_request" in job["if"]
    assert steps_using(job, "actions/download-artifact")
    assert not steps_using(job, "astral-sh/setup-uv")
    assert steps_using(job, COVERAGE_ACTION)


def test_badge_job_saves_coverage_on_push_only() -> None:
    job = ci()["jobs"]["coverage-badge"]

    assert job["permissions"] == {"contents": "write"}
    assert "push" in job["if"]
    assert steps_using(job, COVERAGE_ACTION)


def test_coverage_action_is_pinned_to_a_commit_sha() -> None:
    jobs = ci()["jobs"]

    for name in ("coverage-pr", "coverage-badge"):
        for step in steps_using(jobs[name], COVERAGE_ACTION):
            assert re.search(r"@[0-9a-f]{40}$", step["uses"]), name


def test_coverage_checkout_keeps_no_credentials() -> None:
    jobs = ci()["jobs"]

    for name in ("coverage-pr", "coverage-badge"):
        checkouts = steps_using(jobs[name], "actions/checkout")
        assert checkouts[0]["with"]["persist-credentials"] is False, name


def test_every_python_is_the_dockerfile_version() -> None:
    dockerfile = (ROOT / "Dockerfile").read_text()

    assert "python3.13" in dockerfile
    for name, job in ci()["jobs"].items():
        for step in steps_using(job, "astral-sh/setup-uv"):
            assert step["with"]["python-version"] == "3.13", name


def test_coverage_records_relative_paths_for_the_comment_action() -> None:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text())

    assert pyproject["tool"]["coverage"]["run"]["relative_files"] is True


# --- deploy-dev.yml ---------------------------------------------------------------------


def test_dev_deploy_waits_for_a_completed_ci_run() -> None:
    workflow = load("deploy-dev.yml")

    assert workflow[True]["workflow_run"] == {"workflows": ["CI"], "types": ["completed"]}


def test_dev_deploy_needs_a_green_push_to_master_not_a_schedule() -> None:
    condition = load("deploy-dev.yml")["jobs"]["deploy"]["if"]

    assert "workflow_run.conclusion == 'success'" in condition
    assert "workflow_run.event == 'push'" in condition
    assert "workflow_run.head_branch == 'master'" in condition


def test_dev_deploy_tags_and_builds_the_commit_ci_tested() -> None:
    job = load("deploy-dev.yml")["jobs"]["deploy"]
    checkout = steps_using(job, "actions/checkout")[0]
    tag = [s for s in job["steps"] if s.get("name") == "Tag the commit"][0]

    assert checkout["with"]["ref"] == "${{ github.event.workflow_run.head_sha }}"
    assert checkout["with"]["fetch-depth"] == 0
    assert tag["env"]["SHA"] == "${{ github.event.workflow_run.head_sha }}"


def test_dev_deploy_uses_the_dev_hook_and_environment() -> None:
    job = load("deploy-dev.yml")["jobs"]["deploy"]
    trigger = [s for s in job["steps"] if s.get("name") == "Trigger the Render dev deploy"][0]

    assert job["environment"]["name"] == "development"
    assert trigger["env"]["DEPLOY_HOOK"] == "${{ secrets.RENDER_DEPLOY_HOOK_DEV }}"


# --- deploy-prod.yml --------------------------------------------------------------------


def test_prod_deploy_is_manual_with_a_bump_choice() -> None:
    workflow = load("deploy-prod.yml")

    assert set(workflow[True]) == {"workflow_dispatch"}
    assert workflow[True]["workflow_dispatch"]["inputs"]["bump"]["options"] == [
        "patch",
        "minor",
        "major",
    ]


def test_prod_deploy_checks_ci_before_the_reviewer_is_asked() -> None:
    workflow = load("deploy-prod.yml")

    assert needs_of(workflow["jobs"]["deploy"]) == ["verify"]
    assert "environment" not in workflow["jobs"]["verify"]
    assert workflow["jobs"]["deploy"]["environment"]["name"] == "production"


def test_prod_check_requires_every_gate_but_pip_audit() -> None:
    verify = load("deploy-prod.yml")["jobs"]["verify"]
    check = [s for s in verify["steps"] if s.get("name") == "Check CI passed for this commit"][0]

    assert "for job in build lint test analysis; do" in check["run"]
    assert "pip-audit" not in check["run"]


def test_prod_deploy_only_runs_from_master() -> None:
    verify = load("deploy-prod.yml")["jobs"]["verify"]
    refuse = [s for s in verify["steps"] if s.get("name") == "Refuse to run off master"][0]

    assert "refs/heads/master" in refuse["run"]


def test_prod_deploy_uses_the_prod_hook() -> None:
    job = load("deploy-prod.yml")["jobs"]["deploy"]
    trigger = [s for s in job["steps"] if s.get("name") == "Trigger the Render prod deploy"][0]

    assert trigger["env"]["DEPLOY_HOOK"] == "${{ secrets.RENDER_DEPLOY_HOOK_PROD }}"


# --- uptime.yml -------------------------------------------------------------------------


def uptime_job() -> dict:
    return load("uptime.yml")["jobs"]["health"]


def uptime_script() -> str:
    return uptime_job()["steps"][0]["run"]


def test_uptime_watch_runs_every_15_minutes_and_by_hand() -> None:
    triggers = load("uptime.yml")[True]

    assert triggers["schedule"] == [{"cron": "*/15 * * * *"}]
    assert "workflow_dispatch" in triggers


def test_uptime_watch_holds_no_token_permissions_and_no_secrets() -> None:
    text = (WORKFLOWS / "uptime.yml").read_text()

    assert load("uptime.yml")["permissions"] == {}
    assert "secrets." not in text


def test_uptime_watch_checks_dev_and_prod_independently_from_variables() -> None:
    job = uptime_job()
    text = (WORKFLOWS / "uptime.yml").read_text()

    assert [entry["target"] for entry in job["strategy"]["matrix"]["include"]] == ["dev", "prod"]
    assert job["strategy"]["fail-fast"] is False
    assert "vars.UPTIME_URL_DEV" in text
    assert "vars.UPTIME_URL_PROD" in text


def test_uptime_check_retries_fails_on_error_status_and_compares_the_body() -> None:
    script = uptime_script()

    for flag in ("-f", "--max-time 30", "--retry 4", "--retry-delay 15", "--retry-all-errors"):
        assert flag in script
    assert """'{"status": "ok"}'""" in script


def test_uptime_check_fails_with_a_message_when_the_url_variable_is_missing() -> None:
    script = uptime_script()

    assert 'if [ -z "$SITE_URL" ]' in script
    assert "is not set" in script
    assert "exit 1" in script.split("is not set", 1)[1].split("fi", 1)[0]


def test_uptime_workflow_is_documented() -> None:
    for doc in ("docs/CI-CD.md", ".claude/skills/github-actions/SKILL.md", "CHANGELOG.md"):
        text = (ROOT / doc).read_text().lower()
        assert "uptime" in text, doc


# --- backup.yml -------------------------------------------------------------------------


def backup_job() -> dict:
    return load("backup.yml")["jobs"]["backup"]


def backup_step(name: str) -> dict:
    return [s for s in backup_job()["steps"] if s.get("name") == name][0]


def run_backup_config_check(**env: str) -> subprocess.CompletedProcess[str]:
    script = backup_step("Check the secrets are set")["run"]
    return subprocess.run(  # noqa: S603 - the script comes from this repo
        ["/bin/bash", "-e", "-c", script], env=env, capture_output=True, text=True, check=False
    )


def test_backup_runs_every_sunday_and_by_hand() -> None:
    triggers = load("backup.yml")[True]

    assert set(triggers) == {"schedule", "workflow_dispatch"}
    assert triggers["schedule"] == [{"cron": "17 3 * * 0"}]


def test_backup_holds_no_token_permissions_and_uses_the_backup_environment() -> None:
    assert load("backup.yml")["permissions"] == {}
    assert "permissions" not in backup_job()
    assert backup_job()["environment"]["name"] == "backup"


def test_backup_saves_dev_and_prod_independently_each_from_its_own_secret() -> None:
    strategy = backup_job()["strategy"]

    assert strategy["fail-fast"] is False
    assert strategy["matrix"]["include"] == [
        {"target": "dev", "url_secret": "BACKUP_DATABASE_URL_DEV"},
        {"target": "prod", "url_secret": "BACKUP_DATABASE_URL_PROD"},
    ]
    # `a && b || c` would silently back up dev as prod when the prod secret is missing.
    for name in ("Check the secrets are set", "Dump and encrypt"):
        assert backup_step(name)["env"]["DATABASE_URL"] == "${{ secrets[matrix.url_secret] }}"


def test_backup_restores_the_encrypted_file_before_uploading_it() -> None:
    steps = backup_job()["steps"]
    names = [s["name"] for s in steps]

    assert names == [
        "Check the secrets are set",
        "Install age",
        "Dump and encrypt",
        "Decrypt and restore into a throwaway database",
        "Upload the encrypted backup",
    ]
    assert not any("if" in s or "continue-on-error" in s for s in steps)


def test_backup_dump_goes_straight_into_age_and_never_to_a_file() -> None:
    dump = backup_step("Dump and encrypt")

    # Without pipefail (set by `shell: bash`), a failed pg_dump would still exit 0.
    assert dump["shell"] == "bash"
    assert re.search(r"pg_dump [^|>]*\|\s*age --encrypt", dump["run"].replace("\\\n", " "))
    assert backup_step("Decrypt and restore into a throwaway database")["shell"] == "bash"


def test_backup_restore_check_is_all_or_nothing_and_looks_for_rows() -> None:
    script = backup_step("Decrypt and restore into a throwaway database")["run"]

    assert "age --decrypt" in script
    assert "--single-transaction" in script
    assert "django_migrations" in script


def test_backup_private_key_comes_only_from_its_secret_and_is_never_printed() -> None:
    text = (WORKFLOWS / "backup.yml").read_text()
    uses = [line for line in text.splitlines() if "$AGE_KEY" in line]

    assert set(re.findall(r"AGE_KEY: (.+)", text)) == {"${{ secrets.BACKUP_AGE_KEY }}"}
    assert "set -x" not in text
    for line in uses:
        is_emptiness_check = '[ -n "$AGE_KEY" ]' in line
        is_age_identity = "--identity <(printf '%s\\n' \"$AGE_KEY\")" in line
        assert is_emptiness_check or is_age_identity, line


def test_backup_uploads_only_encrypted_files_for_30_days() -> None:
    uploads = steps_using(backup_job(), "actions/upload-artifact")

    assert len(uploads) == 1
    assert uploads[0]["with"]["path"] == "*.age"
    assert uploads[0]["with"]["retention-days"] == 30
    assert uploads[0]["with"]["if-no-files-found"] == "error"


def test_backup_fails_and_names_each_missing_secret() -> None:
    result = run_backup_config_check(
        DATABASE_URL="", URL_SECRET="BACKUP_DATABASE_URL_PROD", AGE_KEY=""
    )

    assert result.returncode == 1
    assert "BACKUP_DATABASE_URL_PROD" in result.stderr
    assert "BACKUP_AGE_KEY" in result.stderr


def test_backup_config_check_passes_without_printing_the_secrets() -> None:
    result = run_backup_config_check(
        DATABASE_URL="postgres://secret-url", URL_SECRET="BACKUP_DATABASE_URL_DEV", AGE_KEY="k3y"
    )

    assert result.returncode == 0
    assert result.stdout + result.stderr == ""


def test_backup_uses_the_same_postgres_image_as_docker_compose() -> None:
    compose = yaml.safe_load((ROOT / "docker-compose.yml").read_text())

    image = backup_job()["services"]["postgres"]["image"]
    assert image == compose["services"]["postgres"]["image"]


def test_backup_workflow_is_documented() -> None:
    for doc in (
        "docs/CI-CD.md",
        "docs/DATABASE.md",
        "docs/SECURITY.md",
        ".claude/skills/github-actions/SKILL.md",
        "CHANGELOG.md",
    ):
        assert "backup.yml" in (ROOT / doc).read_text(), doc

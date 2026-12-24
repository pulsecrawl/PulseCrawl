"""A tag's ancestry alone is not evidence that it passed full CI."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("release_ci", ROOT / "scripts/check-release-ci.py")
CI = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CI)
SHA = "a" * 40


def run(**overrides):
    return {
        "id": 123, "head_sha": SHA, "head_branch": "main", "event": "push",
        "path": CI.WORKFLOW, "head_repository": {"full_name": CI.REPOSITORY},
        "status": "completed", "conclusion": "success", "run_attempt": 1,
        **overrides,
    }


def test_exact_successful_run_and_complete_jobs_pass():
    assert CI.require_successful_run([run()], SHA)["id"] == 123
    CI.require_successful_jobs([
        {"name": name, "status": "completed", "conclusion": "success"}
        for name in CI.REQUIRED_JOBS
    ])


@pytest.mark.parametrize("overrides", [
    {"head_sha": "b" * 40}, {"head_branch": "feature"}, {"event": "pull_request"},
    {"path": ".github/workflows/other.yml"}, {"head_repository": {"full_name": "fork/repo"}},
    {"status": "in_progress"}, {"conclusion": "failure"}, {"conclusion": "skipped"},
])
def test_wrong_or_unsuccessful_run_is_rejected(overrides):
    with pytest.raises(ValueError):
        CI.require_successful_run([run(**overrides)], SHA)


def test_newer_failed_attempt_cannot_be_masked_by_older_success():
    with pytest.raises(ValueError):
        CI.require_successful_run([run(), run(run_attempt=2, conclusion="failure")], SHA)


@pytest.mark.parametrize("conclusion", ["failure", "skipped", "neutral", None])
@pytest.mark.parametrize("job_name", sorted(CI.REQUIRED_JOBS))
def test_every_required_job_must_succeed(conclusion, job_name):
    jobs = [{"name": name, "status": "completed", "conclusion": "success"}
            for name in CI.REQUIRED_JOBS]
    next(job for job in jobs if job["name"] == job_name)["conclusion"] = conclusion
    with pytest.raises(ValueError):
        CI.require_successful_jobs(jobs)


@pytest.mark.parametrize("missing_job", sorted(CI.REQUIRED_JOBS))
def test_missing_required_job_is_rejected(missing_job):
    jobs = [{"name": name, "status": "completed", "conclusion": "success"}
            for name in CI.REQUIRED_JOBS if name != missing_job]
    with pytest.raises(ValueError):
        CI.require_successful_jobs(jobs)


def environment():
    return {"deployment_branch_policy": {
        "protected_branches": True, "custom_branch_policies": False,
    }, "protection_rules": []}


def test_protected_environment_passes():
    CI.require_protected_environment(environment())


@pytest.mark.parametrize("case", ["no-policy", "custom-policy", "second-reviewer"])
def test_unprotected_environment_is_rejected(case):
    value = environment()
    if case == "no-policy":
        value["deployment_branch_policy"] = None
    elif case == "custom-policy":
        value["deployment_branch_policy"] = {
            "protected_branches": False, "custom_branch_policies": True,
        }
    else:
        value["protection_rules"] = [{
            "type": "required_reviewers", "prevent_self_review": False,
            "reviewers": [{"type": "User", "reviewer": {"id": 1}}],
        }]
    with pytest.raises(ValueError):
        CI.require_protected_environment(value)

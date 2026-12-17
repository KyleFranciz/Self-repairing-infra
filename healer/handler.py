import os

import boto3

# Local tests import this as healer.handler; Lambda imports handler.py at the ZIP root.
try:
    from .diagnose import diagnose
    from .evidence import alarm_details, recent_error_lines, terraform_files
    from .github_issue import create_issue
    from .guardrails import check
except ImportError:
    from diagnose import diagnose
    from evidence import alarm_details, recent_error_lines, terraform_files
    from github_issue import create_issue
    from guardrails import check


def _parameter(name):
    return boto3.client("ssm").get_parameter(
        Name=name,
        WithDecryption=True,
    )[
        "Parameter"
    ]["Value"]


def handler(event, _context):
    alarm = alarm_details(event)
    function_name = os.environ["APP_FUNCTION_NAME"]
    repository = os.environ["GITHUB_REPO"]
    token = _parameter(os.environ["GITHUB_TOKEN_PARAM"])
    paths = [path for path in os.environ["TERRAFORM_PATHS"].split(",") if path]
    # get the logs from aws
    logs = recent_error_lines(boto3.client("logs"), function_name)
    # get the terraform files from github
    current_files = terraform_files(token, repository, paths)
    provider = os.environ.get("MODEL_PROVIDER", "anthropic")
    model_id = os.environ["MODEL_ID"]
    anthropic_key = (
        _parameter(os.environ["ANTHROPIC_KEY_PARAM"])
        if provider == "anthropic"
        else None
    )

    try:
        diagnosis = diagnose(
            alarm,
            logs,
            current_files,
            provider,
            model_id,
            anthropic_key,
        )
        accepted, rejection, diff = check(diagnosis, current_files)
    except (ValueError, KeyError, TypeError) as error:
        diagnosis = {
            "cause": "The model response could not be validated.",
            "confidence": "low",
            "explanation": str(error),
            "is_infrastructure_problem": False,
        }
        accepted, rejection, diff = False, str(error), ""

    issue = create_issue(
        token,
        repository,
        alarm,
        diagnosis,
        logs,
        diff if accepted else "",
        rejection,
    )
    return {"issue": issue, "accepted": accepted, "rejection": rejection}

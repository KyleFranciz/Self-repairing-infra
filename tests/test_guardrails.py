from healer.guardrails import changed_line_count, check, proposed_diff


def test_accepts_small_timeout_change():
    current = 'resource "aws_lambda_function" "app" {\n  timeout = 1\n}\n'
    proposed = 'resource "aws_lambda_function" "app" {\n  timeout = 10\n}\n'
    ok, reason, diff = check(
        {
            "confidence": "high",
            "file": "infra/app/main.tf",
            "new_content": proposed,
            "is_infrastructure_problem": True,
        },
        {"infra/app/main.tf": current},
    )
    assert ok is True
    assert reason == ""
    assert "timeout = 10" in diff


def test_rejects_low_confidence_and_outside_file():
    result = {
        "confidence": "low",
        "file": "infra/platform/main.tf",
        "new_content": "unsafe",
        "is_infrastructure_problem": True,
    }
    ok, reason, _ = check(result, {"infra/app/main.tf": "safe"})
    assert ok is False
    assert "confidence" in reason


def test_rejects_wildcard_and_empty_replacement():
    current = 'resource "aws_iam_role" "app" {}\n'
    proposed = 'resource "aws_iam_role" "app" {\n  actions = ["*"]\n}\n'
    result = {
        "confidence": "high",
        "file": "infra/app/main.tf",
        "new_content": proposed,
        "is_infrastructure_problem": True,
    }
    ok, reason, _ = check(result, {"infra/app/main.tf": current})
    assert ok is False
    assert "wildcard" in reason

    result["new_content"] = ""
    ok, reason, _ = check(result, {"infra/app/main.tf": current})
    assert ok is False
    assert "complete replacement" in reason


def test_changed_line_limit():
    diff = proposed_diff("a\n", "".join(f"{i}\n" for i in range(40)))
    assert changed_line_count(diff) > 30

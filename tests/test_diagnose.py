import json
from pathlib import Path

import pytest

from healer import diagnose
from healer.diagnose import parse_response
from healer.guardrails import changed_line_count, check


def test_parses_model_contract():
    result = parse_response(json.dumps({
        "cause": "The timeout is too short.",
        "confidence": "high",
        "file": "infra/app/main.tf",
        "new_content": "content",
        "explanation": "The request takes longer than the limit.",
        "is_infrastructure_problem": True,
    }))
    assert result["confidence"] == "high"


def test_rejects_invalid_contract():
    with pytest.raises((ValueError, json.JSONDecodeError)):
        parse_response('{"cause": "missing fields"}')


def test_timeout_proposal_requires_observed_log_and_passes_guardrails(monkeypatch):
    path = "infra/app/variables.tf"
    current = (Path(__file__).resolve().parents[1] / path).read_text()
    proposed = current.replace("default     = 1\n", "default     = 10\n", 1)
    log = "REPORT RequestId: demo\tDuration: 1000.00 ms\tStatus: timeout"
    answer = {
        "cause": "The Lambda timeout is too short.",
        "confidence": "high",
        "file": path,
        "new_content": proposed,
        "explanation": "A timeout probably happened.",
        "is_infrastructure_problem": True,
    }
    monkeypatch.setattr(diagnose, "_anthropic", lambda *_: json.dumps(answer))

    with pytest.raises(ValueError, match="did not quote"):
        diagnose.diagnose({}, [log], {path: current}, "anthropic", "demo")

    answer["explanation"] = f"{log}\nThe request hit the one-second limit."
    diagnosis = diagnose.diagnose({}, [log], {path: current}, "anthropic", "demo")
    accepted, reason, diff = check(diagnosis, {path: current})
    assert accepted, reason
    assert changed_line_count(diff) == 2


def test_declines_to_diagnose_without_app_logs():
    with pytest.raises(ValueError, match="Insufficient evidence"):
        diagnose.diagnose({}, [], {}, "anthropic", "demo")

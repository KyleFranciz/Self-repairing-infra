import json

import pytest

from healer.diagnose import parse_response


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

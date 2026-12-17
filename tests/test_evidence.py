from healer.evidence import alarm_details, recent_error_lines


def test_extracts_alarm_details():
    details = alarm_details({
        "detail": {
            "alarmName": "demo",
            "state": {"value": "ALARM", "reason": "errors"},
            "previousState": {"value": "OK"},
            "configuration": {"metricName": "Errors"},
        }
    })
    assert details["alarm_name"] == "demo"
    assert details["previous_state"] == "OK"


def test_filters_and_caps_logs():
    class FakeLogs:
        def filter_log_events(self, **_kwargs):
            return {
                "events": [
                    {"message": f"ERROR line {i}"}
                    for i in range(60)
                ] + [{"message": "normal line"}]
            }

    lines = recent_error_lines(FakeLogs(), "demo", now_ms=1000)
    assert len(lines) == 50
    assert all("ERROR" in line for line in lines)


def test_keeps_lambda_timeout_report():
    timeout = (
        "REPORT RequestId: demo\tDuration: 1000.00 ms\t"
        "Memory Size: 128 MB\tStatus: timeout"
    )

    class FakeLogs:
        def filter_log_events(self, **_kwargs):
            return {"events": [
                {"message": "START RequestId: demo"},
                {"message": timeout},
            ]}

    assert recent_error_lines(FakeLogs(), "demo") == [timeout]

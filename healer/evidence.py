import base64
import json
import time
import urllib.parse
import urllib.request

ERROR_MARKERS = ("Task timed out", "Status: timeout", "ERROR", "Exception")


def alarm_details(event):
    detail = event.get("detail", {})
    state = detail.get("state", {})
    previous = detail.get("previousState", {})
    return {
        "alarm_name": detail.get("alarmName", ""),
        "state": state.get("value", ""),
        "reason": state.get("reason", ""),
        "timestamp": state.get("timestamp", ""),
        "previous_state": previous.get("value", ""),
        "configuration": detail.get("configuration", {}),
    }


def recent_error_lines(logs_client, function_name, now_ms=None):
    now_ms = now_ms or int(time.time() * 1000)
    result = logs_client.filter_log_events(
        logGroupName=f"/aws/lambda/{function_name}",
        startTime=now_ms - (15 * 60 * 1000),
        endTime=now_ms,
    )
    lines = [
        event.get("message", "").strip()
        for event in result.get("events", [])
        if any(marker in event.get("message", "") for marker in ERROR_MARKERS)
    ]
    return [line for line in lines if line][:50]


def github_file(token, repository, path):
    """function to get the files from the repo for context to the agent"""
    url = (
        f"https://api.github.com/repos/{repository}/contents/{urllib.parse.quote(path)}"
    )
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "User-Agent": "self-healing-infra",
        },
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        payload = json.load(response)
    return base64.b64decode(payload["content"]).decode("utf-8")


def terraform_files(token, repository, paths):
    return {path: github_file(token, repository, path) for path in paths}

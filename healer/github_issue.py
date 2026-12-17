import json
import urllib.parse
import urllib.request


def _request(token, repository, path, method="GET", payload=None):
    url = f"https://api.github.com/repos/{repository}/{path}"
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "User-Agent": "self-healing-infra",
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        return json.load(response)


def has_open_incident(token, repository, alarm_name):
    query = urllib.parse.urlencode({
        "q": f'repo:{repository} is:issue is:open label:incident "{alarm_name}" in:title'
    })
    url = f"https://api.github.com/search/issues?{query}"
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "User-Agent": "self-healing-infra",
        },
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        return bool(json.load(response).get("items"))


def format_body(alarm, logs, diagnosis, diff, rejection):
    status = "fix rejected" if rejection else "fix accepted for human review"
    rejection_text = f"**Rejection reason:** {rejection}" if rejection else ""
    proposed_file = f"File: `{diagnosis['file']}`\n" if diff else ""
    return f"""## What happened
- Alarm: `{alarm.get("alarm_name")}`
- Time: `{alarm.get("timestamp")}`
- Reason: {alarm.get("reason")}
- Previous state: `{alarm.get("previous_state")}`

## Evidence
```text
{chr(10).join(logs[:10])}
```

## Diagnosis
**Status:** {status}

- Cause: {diagnosis.get("cause", "No valid diagnosis was returned.")}
- Confidence: `{diagnosis.get("confidence", "unknown")}`
- Explanation: {diagnosis.get("explanation", "The diagnosis could not be validated.")}

## Proposed change
{proposed_file}```diff
{diff or "No safe change was accepted."}
```

{rejection_text}

## How to apply it
Review the diff first, then run:

```text
cd infra/app
terraform plan
terraform apply
```

**A human must review this issue before applying any change. The Healer never changes AWS resources.**
"""


def create_issue(token, repository, alarm, diagnosis, logs, diff, rejection):
    title = f"[incident] {alarm['alarm_name']}: {diagnosis.get('cause', 'diagnosis unavailable')[:100]}"
    if has_open_incident(token, repository, alarm["alarm_name"]):
        return None
    return _request(
        token,
        repository,
        "issues",
        method="POST",
        payload={
            "title": title,
            "body": format_body(alarm, logs, diagnosis, diff, rejection),
            "labels": ["incident"],
        },
    )

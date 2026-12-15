import difflib


def proposed_diff(current, proposed):
    return "".join(
        difflib.unified_diff(
            current.splitlines(keepends=True),
            proposed.splitlines(keepends=True),
            fromfile="current",
            tofile="proposed",
        )
    )


def changed_line_count(diff):
    return sum(
        line.startswith(("+", "-"))
        and not line.startswith(("+++", "---"))
        for line in diff.splitlines()
    )


def check(diagnosis, current_files):
    if diagnosis.get("confidence") != "high":
        return False, "confidence must be high before proposing a fix", ""
    if not diagnosis.get("is_infrastructure_problem"):
        return False, "model classified this as an application problem", ""

    path = diagnosis.get("file", "")
    if not path.startswith("infra/app/") or path not in current_files:
        return False, "proposed file must be an existing file inside infra/app/", ""

    proposed = diagnosis.get("new_content", "")
    if not isinstance(proposed, str) or not proposed:
        return False, "new_content must contain the complete replacement file", ""

    current = current_files[path]
    diff = proposed_diff(current, proposed)
    if changed_line_count(diff) > 30:
        return False, "proposed diff is larger than 30 changed lines", diff
    if "*" in diff:
        return False, "proposed change contains a wildcard", diff
    if any(line.startswith("- resource ") for line in diff.splitlines()):
        return False, "proposed change deletes a Terraform resource", diff
    return True, "", diff

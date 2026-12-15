# Self-Healing Cloud

An AWS demo app monitored by a read-only AI Healer. When the app fails, the Healer gathers evidence, proposes a Terraform-only fix, and opens a GitHub issue for human review.

> The Healer suggests the fix; a human applies it. The Healer never changes AWS resources.

## Architecture

API Gateway HTTP API -> app Lambda -> DynamoDB. A CloudWatch Errors alarm sends an EventBridge event to the Healer Lambda. The Healer reads recent logs and Terraform from GitHub, asks Claude for a JSON diagnosis, validates the proposed diff, and opens one GitHub issue per open incident.

## Local setup

Requirements: AWS CLI, Terraform 1.10+, Python 3.12, and `uv`.

```text
uv sync
uv run pytest
```

## Deploy the app

The app and platform are separate Terraform root modules. This prevents the Healer from proposing changes to its own alarm or permissions.

```text
cd infra/app
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform validate
terraform plan
terraform apply
terraform output app_function_name
terraform output api_url
```

The default timeout is one second so `/slow` demonstrates the incident. Do not run `apply` until you are ready to create AWS resources.

## Prepare the secret

Create a GitHub fine-grained token by hand as an SSM SecureString at:

```text
/self-healing/cloud-agent-demo
```

The token should be limited to this repository with Issues read/write and Contents read. Never put its value in Terraform or Git.

## Deploy the platform

Use the app Lambda name from the previous output and choose a Claude cross-region
inference profile available to your account. Copy the exact profile ID from the
Bedrock console; do not use the display name.

```text
cd infra/platform
cp terraform.tfvars.example terraform.tfvars
# Edit app_function_name, model_id, and model_foundation_id in terraform.tfvars.
terraform init
terraform validate
terraform plan
terraform apply
```

The platform defaults to `model_resource_type = "inference-profile"` for
cross-region Bedrock access. Use `foundation-model` only when Bedrock gives
your account direct access to that model. For an inference profile, also set
`model_foundation_id` to the underlying foundation model ID shown by Bedrock.

The Healer has no AWS write permissions. It can read the configured alarm/log evidence, read its SSM parameters, call Bedrock, and write its own logs.

## Demo flow

See [`chaos/README.md`](chaos/README.md) for the intentional timeout scenario. In short: call `GET /slow`, wait for the alarm, review the GitHub issue, change the timeout to ten seconds by hand, apply the reviewed Terraform change, and confirm the alarm returns to OK.

## Layout

- `app/` — demo Lambda code
- `healer/` — evidence gathering, diagnosis, guardrails, and GitHub issue creation
- `infra/app/` — Terraform for API Gateway, the app Lambda, and DynamoDB
- `infra/platform/` — Terraform for monitoring, EventBridge, and the Healer
- `tests/` — local unit tests using fake AWS/model data
- `chaos/` — repeatable failure instructions
- `docs/` — results and project documentation

The three live demo runs belong in [`docs/results.md`](docs/results.md).

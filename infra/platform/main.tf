provider "aws" {
  region = var.aws_region
}

data "aws_caller_identity" "current" {}

locals {
  model_arn = "arn:aws:bedrock:${var.aws_region}:${data.aws_caller_identity.current.account_id}:${var.model_resource_type}/${var.model_id}"
}

data "archive_file" "healer" {
  type        = "zip"
  source_dir  = "${path.module}/../../healer"
  output_path = "${path.module}/healer.zip"
}

resource "aws_cloudwatch_metric_alarm" "app_errors" {
  alarm_name          = var.alarm_name
  alarm_description   = "App Lambda errors start the read-only Healer."
  namespace           = "AWS/Lambda"
  metric_name         = "Errors"
  dimensions          = { FunctionName = var.app_function_name }
  statistic           = "Sum"
  period              = 60
  evaluation_periods  = 1
  comparison_operator = "GreaterThanThreshold"
  threshold           = 0
  treat_missing_data  = "notBreaching"
  tags                = var.tags
}

resource "aws_iam_role" "healer" {
  name = "self-healing-demo-healer-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })
}

data "aws_iam_policy_document" "healer" {
  statement {
    sid       = "ReadAlarm"
    effect    = "Allow"
    actions   = ["cloudwatch:DescribeAlarms", "cloudwatch:GetMetricData"]
    resources = ["*"]
  }

  statement {
    sid       = "ReadAppLogs"
    effect    = "Allow"
    actions   = ["logs:FilterLogEvents"]
    resources = ["arn:aws:logs:${var.aws_region}:${data.aws_caller_identity.current.account_id}:log-group:/aws/lambda/${var.app_function_name}:*"]
  }

  statement {
    sid     = "ReadSecrets"
    effect  = "Allow"
    actions = ["ssm:GetParameter"]
    resources = [
      "arn:aws:ssm:${var.aws_region}:${data.aws_caller_identity.current.account_id}:parameter${var.github_token_param}",
      "arn:aws:ssm:${var.aws_region}:${data.aws_caller_identity.current.account_id}:parameter${var.anthropic_key_param}"
    ]
  }

  dynamic "statement" {
    for_each = var.model_provider == "bedrock" && var.model_resource_type == "inference-profile" ? [1] : []
    content {
      sid       = "AskBedrockProfile"
      effect    = "Allow"
      actions   = ["bedrock:InvokeModel"]
      resources = [local.model_arn]
    }
  }

  dynamic "statement" {
    for_each = var.model_provider == "bedrock" && var.model_resource_type == "inference-profile" && var.model_foundation_id != "" ? [1] : []
    content {
      sid     = "AskProfileFoundationModels"
      effect  = "Allow"
      actions = ["bedrock:InvokeModel"]
      resources = [
        "arn:aws:bedrock:*::foundation-model/${var.model_foundation_id}",
        "arn:aws:bedrock:::foundation-model/${var.model_foundation_id}"
      ]
    }
  }

  dynamic "statement" {
    for_each = var.model_provider == "bedrock" && var.model_resource_type == "foundation-model" ? [1] : []
    content {
      sid       = "AskBedrockFoundationModel"
      effect    = "Allow"
      actions   = ["bedrock:InvokeModel"]
      resources = [local.model_arn]
    }
  }

  statement {
    sid    = "WriteOwnLogs"
    effect = "Allow"
    actions = [
      "logs:CreateLogGroup",
      "logs:CreateLogStream",
      "logs:PutLogEvents"
    ]
    resources = [
      "arn:aws:logs:${var.aws_region}:${data.aws_caller_identity.current.account_id}:log-group:/aws/lambda/self-healing-demo-healer",
      "arn:aws:logs:${var.aws_region}:${data.aws_caller_identity.current.account_id}:log-group:/aws/lambda/self-healing-demo-healer:*"
    ]
  }
}

resource "aws_iam_role_policy" "healer" {
  name   = "self-healing-demo-healer-policy"
  role   = aws_iam_role.healer.id
  policy = data.aws_iam_policy_document.healer.json
}

resource "aws_lambda_function" "healer" {
  function_name = "self-healing-demo-healer"
  role          = aws_iam_role.healer.arn
  # The archive contains healer/*.py at its root, so Lambda imports handler.py directly.
  handler          = "handler.handler"
  runtime          = "python3.12"
  timeout          = 60
  memory_size      = 256
  filename         = data.archive_file.healer.output_path
  source_code_hash = data.archive_file.healer.output_base64sha256

  environment {
    variables = {
      APP_FUNCTION_NAME   = var.app_function_name
      GITHUB_REPO         = var.github_repo
      TERRAFORM_PATHS     = var.terraform_paths
      MODEL_PROVIDER      = var.model_provider
      MODEL_ID            = var.model_id
      GITHUB_TOKEN_PARAM  = var.github_token_param
      ANTHROPIC_KEY_PARAM = var.anthropic_key_param
    }
  }

  tags = var.tags
}

resource "aws_cloudwatch_log_group" "healer" {
  name              = "/aws/lambda/${aws_lambda_function.healer.function_name}"
  retention_in_days = 7
  tags              = var.tags
}

resource "aws_cloudwatch_event_rule" "alarm" {
  name = "${var.alarm_name}-route"
  event_pattern = jsonencode({
    source      = ["aws.cloudwatch"]
    detail-type = ["CloudWatch Alarm State Change"]
    detail = {
      alarmName = [var.alarm_name]
      state     = { value = ["ALARM"] }
    }
  })
}

resource "aws_cloudwatch_event_target" "healer" {
  rule = aws_cloudwatch_event_rule.alarm.name
  arn  = aws_lambda_function.healer.arn
}

resource "aws_lambda_permission" "events" {
  statement_id  = "AllowEventBridgeInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.healer.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.alarm.arn
}

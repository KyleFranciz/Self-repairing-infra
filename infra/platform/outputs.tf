output "alarm_name" {
  value = aws_cloudwatch_metric_alarm.app_errors.alarm_name
}

output "healer_function_name" {
  value = aws_lambda_function.healer.function_name
}

output "event_rule_name" {
  value = aws_cloudwatch_event_rule.alarm.name
}

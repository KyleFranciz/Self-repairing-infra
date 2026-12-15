output "api_url" {
  value       = aws_apigatewayv2_api.app.api_endpoint
  description = "Base URL for the demo API."
}

output "app_function_name" {
  value       = aws_lambda_function.app.function_name
  description = "Lambda name passed to the platform module."
}

output "notes_table_name" {
  value       = aws_dynamodb_table.notes.name
  description = "DynamoDB table used by the app."
}

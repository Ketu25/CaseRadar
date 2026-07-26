output "lambda_function_name" {
  value = aws_lambda_function.case_tracker.function_name
}

output "dynamodb_table_name" {
  value = aws_dynamodb_table.case_status.name
}

output "sns_topic_arn" {
  value = aws_sns_topic.status_updates.arn
}

output "ssm_parameter_name" {
  value = aws_ssm_parameter.receipt_numbers.name
}

output "cloudwatch_log_group" {
  value = aws_cloudwatch_log_group.lambda.name
}

output "schedule_name" {
  value = aws_scheduler_schedule.case_check.name
}

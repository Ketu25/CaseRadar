resource "aws_cloudwatch_log_group" "lambda" {
  name              = "/aws/lambda/${var.project_name}"
  retention_in_days = var.log_retention_days
}

resource "aws_cloudwatch_metric_alarm" "lambda_errors" {
  alarm_name          = "${var.project_name}-lambda-errors"
  comparison_operator = "GreaterThanOrEqualToThreshold"
  evaluation_periods  = 1
  metric_name         = "Errors"
  namespace           = "AWS/Lambda"
  period              = 3600
  statistic           = "Sum"
  threshold           = 1
  treat_missing_data  = "notBreaching"
  alarm_description   = "Fires when the USCIS case tracker Lambda fails — e.g. USCIS changed their HTML structure, or a receipt number lookup failed."

  dimensions = {
    FunctionName = aws_lambda_function.case_tracker.function_name
  }

  alarm_actions = [aws_sns_topic.status_updates.arn]
}
